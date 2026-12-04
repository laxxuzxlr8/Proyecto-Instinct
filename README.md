# Proyecto Instinct

**Instinct** es un intérprete de un lenguaje de programación propio (`.ins`) + un mundo 2D simulado por turnos + una aplicación visual. Escribes "criaturas" en el lenguaje Instinct, las colocas en un mapa y las ves competir por sobrevivir. Tú juegas a ser la naturaleza: cargas, colocas, das *play* y observas; solo controlas el tiempo.

La temática es **The Last of Us**: tres facciones en guerra a tres bandas —el hongo **Cordyceps** (infectados), las **Fireflies** (milicia que se refugia y reconstruye) y los **Hunters** (saqueadores nómadas)— sobre una ciudad en cuarentena. Pero la temática es decorado: el motor es genérico y admite cualquier criatura, terreno u objeto que escribas.

---

## Índice
1. [Requisitos y ejecución](#requisitos-y-ejecución)
2. [Arquitectura](#arquitectura)
3. [El lenguaje Instinct](#el-lenguaje-instinct)
4. [El mundo](#el-mundo)
5. [Mecánicas](#mecánicas)
6. [Las 12 criaturas](#las-12-criaturas)
7. [Formatos de fichero](#formatos-de-fichero)
8. [La aplicación](#la-aplicación-controles)
9. [Decisiones de diseño (POO)](#decisiones-de-diseño-poo)

---

## Requisitos y ejecución

- **Python 3.13** (debería valer 3.10+).
- Dependencias: `pygame` (solo la app visual) y `pytest` (tests). Instala con:

```bash
pip install -r requirements.txt
```

Tres formas de ejecutar:

```bash
python app/main.py      # Aplicación visual (ventana pygame)
python run.py [ticks]    # Simulación headless en la terminal (demo de 3 facciones)
python -m pytest -q      # La batería de tests (~676)
```

**La simulación completa corre sin interfaz** (requisito del proyecto): el motor (`world/`, `runtime/`) no depende de pygame. `run.py` lo demuestra dibujando la grilla en texto.

---

## Arquitectura

Dependencias en **una sola dirección** y motor *headless-first*:

```
app  →  (runtime / world)  →  catalog  →  language  →  errors
```

| Paquete | Responsabilidad |
|---|---|
| `language/` | Front-end del compilador (lexer → parser → checker), AST con evaluación, reglas de tipos. |
| `catalog/` | Catálogo de nombres: acciones, funciones, percepciones y constantes del lenguaje. |
| `world/` | El modelo: entidades (terreno/objeto/criatura), grilla y mundo. El núcleo POO. |
| `runtime/` | Ejecución sobre el mundo: intérprete de turnos, percepciones, ruido, simulación. |
| `loading/` | Cargadores resilientes de `.te` / `.ob` / `.map` / `.ins` (errores con línea). |
| `app/` | Interfaz pygame (geometría isométrica, render, inspector, animaciones). |

El mundo y la interfaz están **separados**: la app observa y controla el tiempo, pero toda la simulación vive en `world/` + `runtime/`.

---

## El lenguaje Instinct

Un archivo `.ins` tiene **cabecera** + **cuerpo**. Es *case-sensitive*; los nombres empiezan por letra o `_` y siguen con alfanuméricos o `_`. La indentación es irrelevante. `#` comenta hasta el final de la línea.

Solo hay **5 palabras reservadas**: `if`, `goto`, `and`, `or`, `not`. Todo lo demás (acciones, funciones, percepciones, constantes) son **nombres resueltos contra el catálogo**.

### Cabecera

La primera línea no vacía debe ser `creature <Nombre>`. Las demás claves, en cualquier orden:

| Clave | Obligatoria | Valor | Significado |
|---|---|---|---|
| `creature` | ✅ | nombre | Nombre de la especie. |
| `faction` | ✅ | nombre | Facción (define amigo/enemigo). |
| `health` | ✅ | entero > 0 | Vida inicial (= su "reserva"). |
| `vision` | ✅ | entero ≥ 1 | Radio de visión (distancia Chebyshev). |
| `lifespan` | ✅ | entero > 0 | Edad máxima; al alcanzarla, muere. |
| `hearing` | — | entero ≥ 1 | Radio de oído (extensión; por defecto = `vision`). |
| `infected` | — | 0 ó 1 | Si nace infectada (extensión; por defecto 0). |
| `ammo` | — | entero ≥ 0 | Munición inicial (extensión; por defecto 0). |

### Cuerpo

Empieza en la etiqueta obligatoria `start:`. Cada línea es **una** de:

- Comentario `# ...`
- Etiqueta `nombre:`
- Salto `goto nombre`
- Salto condicional `if <expr> goto nombre`
- Asignación `nombre = <expr>`
- Acción `accion(args)` (sola en su línea)

### Expresiones y tipos

Dos tipos: **enteros** y **texto** (`"..."`). Una variable puede cambiar de tipo al reasignarse. Los operadores (salvo los lógicos) exigen que ambos lados sean del **mismo tipo**, o es error en ejecución. El texto solo admite `==` y `!=`.

Operadores por **precedencia** (de mayor a menor, como en Python):

1. Paréntesis y llamadas a función
2. Unario `-` y `not`
3. `*`, `/`, `%`  (la división `/` es **entera**)
4. `+`, `-`
5. Comparaciones `<  <=  >  >=  ==  !=`  (dan 1 ó 0)
6. `and`
7. `or`

Para los lógicos, **falso** = el entero `0` y el texto vacío `""`; verdadero todo lo demás. `and`/`or` evalúan con cortocircuito y devuelven `1`/`0`.

### Acciones

Todas **consumen el turno** menos `say`. `dx,dy ∈ {-1,0,1}`; el objetivo es la casilla adyacente (incluidas diagonales), o `(0,0)` para la propia.

| Acción | Efecto |
|---|---|
| `wait(n)` | No hace nada durante `n` turnos (duerme `n-1` más). |
| `move(dx,dy,speed)` | Avanza hasta `speed` casillas en esa dirección; se detiene ante lo no pisable. |
| `attack(dx,dy,damage)` | Quita `damage` a lo que haya en la casilla objetivo. |
| `consume(dx,dy,damage,heal)` | Ataca por `damage` y cura `heal` al actor (comer/morder). |
| `reproduce(dx,dy,health)` | Si la casilla está libre y el actor tiene vida de sobra, nace una cría con `health` (descontada del padre). |
| `roar(value)` | Emite un sonido fuerte con un mensaje (lo oyen `roars_near` / `last_roar`; también aparece en el feed). |
| `say(value)` | Escribe en el log. **No consume turno.** |
| `build(dx,dy,amount)` | Levanta una **Barricada** en la casilla libre, gastando `amount` de vida. |
| `shoot(dx,dy,damage)` | Dispara en línea recta hasta el alcance de visión; el primer ocupante recibe `damage`. Gasta 1 de `ammo` y hace mucho ruido. Sin munición o sin dirección, no dispara (pero gasta el turno). |
| `trap(dx,dy,amount)` | Coloca un **Cepo** en la casilla libre, gastando `amount`. Detona con un enemigo adyacente de otra facción. |
| `stock(dx,dy,amount)` | Deposita `amount` de vida propia en una estructura **aliada** adyacente (conversión 1:2). |
| `reload(dx,dy)` | Recarga la munición a tope desde una fuente adyacente: una estructura **aliada** (el Refugio) o una caja **Supplies**, gastando reserva de la fuente. |

Las 7 primeras son la **base** del enunciado; `build`/`shoot`/`trap`/`stock`/`reload` son extensiones.

### Funciones

| Función | Devuelve |
|---|---|
| `see(x,y)` | Una constante (ver abajo): qué hay en esa casilla **absoluta**. |
| `name(x,y)` | El nombre (texto) de la criatura/objeto/terreno; `""` si está fuera de visión o del mapa. |
| `free(x,y)` | `1` si la casilla es pisable ahora mismo (en visión, en mapa, terreno transitable y libre); `0` si no. |
| `contaminated(x,y)` | `1` si la casilla tiene esporas (en visión y mapa); `0` si no. |

`see`/`name` son base; `free`/`contaminated` son extensiones que permiten "mirar antes de pisar" sin confundir agua (que `see` ve como GROUND) con obstáculo, ni pisar esporas sin querer.

### Constantes de `see`

| Constante | Valor | Significado |
|---|---|---|
| `NONE` | -1 | Fuera del radio de visión. |
| `GROUND` | 0 | Suelo libre. |
| `OBJECT` | 1 | Un objeto (o el borde del mapa, que actúa como muro). |
| `ALLY` | 2 | Una criatura de tu facción (o tu propia casilla). |
| `ENEMY` | 3 | Una criatura de otra facción. |

### Percepciones

Variables de **solo lectura** que el simulador rellena al empezar cada turno (son como una foto del mundo; `random` cambia en cada lectura). Asignarles un valor es error de compilación.

- **Sobre sí misma:** `health`, `age`, `lifespan`, `vision`, `species`, `faction`, `x`, `y`, `terrain_here`, `reserve_here`, `infected`, `bitten`, `ammo`, `in_shelter`.
- **Sobre el mundo:** `width`, `height`, `tick`, `total_creatures`, `total_allies`, `total_enemies`, `random` (0–99).
- **Sobre lo cercano** (distancia Chebyshev = máx de |dx|,|dy|):
  - Conteos: `allies_near`, `enemies_near`, `objects_near`.
  - Vectores al más cercano de cada tipo (`*_dist` = -1 si no hay; `*_dx`/`*_dy` = signo de la dirección): `enemy_*`, `ally_*`, `object_*`, `spore_*` (esporas), `cover_*` (terreno que oculta), `supply_*` (objeto "Supplies"), `home_*` (estructura propia), `threat_*` (estructura enemiga).
  - `enemy_infected` (1 si el enemigo más cercano está infectado), `home_reserve` (provisiones de tu estructura cercana).
  - Sonido: `roars_near`, `last_roar` (último mensaje de rugido oído), `sound_dx`/`sound_dy`/`sound_dist` (vector al sonido dominante oído).

Las propias, las de mundo, los conteos, `enemy/ally/object_*` y `roars_near/last_roar` son **base**; el resto son extensiones de la temática.

### Modelo de ejecución

1. El mundo avanza por **ticks**. En cada tick, toda criatura viva juega **un turno**, en orden **sorteado al azar** (con un generador sembrado → reproducible).
2. Al empezar el turno se recalculan todas las percepciones.
3. La criatura ejecuta desde donde se quedó (la primera vez, `start:`). Asignaciones, saltos, etiquetas y `say` **no** consumen turno.
4. El turno termina al ejecutar **una acción** (salvo `say`). Se recuerda la posición para el próximo turno.
5. Máximo **100 líneas por turno**; si las agota sin accionar, el turno termina como un `wait(1)`.
6. Al llegar al final del archivo, el próximo turno empieza de nuevo en `start:`.
7. Las variables **conservan su valor** entre turnos (memoria). Una cría nace sin variables, con edad 0, en `start:`, y recibe su primer turno el tick siguiente.

### Errores

- **De compilación** (sin simular): línea mal formada, etiqueta inexistente o duplicada, falta una clave de cabecera o `start:`, valor inválido en cabecera, expresión mal formada, asignar a una percepción/constante, o acción/función desconocida o con aridad incorrecta. La app **rechaza el archivo e informa de la línea**, y sigue con los demás.
- **De ejecución**: división (o módulo) por cero, leer una variable antes de asignarla, `dx/dy` fuera de `{-1,0,1}`, mezclar entero y texto, o usar texto donde se espera número. La criatura **muere en el acto** y se registra con su línea.

---

## El mundo

La grilla es rectangular. Cada casilla tiene **siempre un terreno** y, encima, **como mucho** un objeto **o** una criatura (nunca ambos). Toda entidad tiene una **reserva** que `attack`/`consume` pueden mermar:

- **Terreno**: se pisa; la reserva es su recurso, que regenera `regen`/tick hasta `resource_max`; a 0 sigue existiendo.
- **Objeto**: no se pisa; reserva fija (no regenera); a 0 **desaparece** y queda el terreno.
- **Criatura**: no se pisa; su "reserva" es la vida; a 0 **muere**.

### Terrenos (`terrains/*.te`)

| Nombre | Char | Notas |
|---|---|---|
| Grass | `.` | Suelo base, regenera recurso. |
| Asphalt | `,` | Suelo urbano. |
| Cover | `"` | **Oculta** al ocupante (`conceals`): `see` lo percibe como GROUND → sigilo. |
| Water | `~` | **No pisable** (`walkable 0`). |

### Objetos (`objects/*.ob`)

**Inertes / recurso** (se pueden consumir como material o comida): Rock `#`, Tree `T`, DeadTree `t`, Car `o`, Supplies `$`.

**Estructuras vivas** (proyectan un efecto de área cada tick mientras sigan en pie):
- **Refugio** `R` (fireflies): proyecta **cobijo** en su radio (`shelter_radius`, inmune a esporas) y **cura** a los aliados heridos cercanos gastando sus provisiones (`reserve`), sin bajar de su vida estructural. Sin provisiones, no cura.
- **Hive** `H` (cordyceps): **siembra y refuerza esporas** en su radio (`spread_radius`). Al derribarlo, la zona se reseca sola.

**Generados por la simulación** (nacen del juego, no se autoran en ficheros): Barricade `=` (de `build`), Trap `^` (de `trap`), Corpse `%` (humano muerto por un cordyceps; **reanima** pasados unos ticks en la especie que lo mató).

### Fin de cada tick

Tras los turnos, en orden: (1) toda criatura `-1` vida, `+1` edad; (2) muere quien tenga vida ≤ 0 o edad ≥ lifespan; (3) avanzan las infecciones; (4) las estructuras reproyectan sus campos; (5) el terreno regenera y las esporas evolucionan; (6) los objetos hacen su tick (el cadáver reanima); (7) los objetos a reserva ≤ 0 desaparecen.

---

## Mecánicas

- **Facciones (guerra a 3 bandas).** Amigo/enemigo es binario: misma facción = ALLY, otra = ENEMY. Cordyceps, Fireflies y Hunters son enemigos entre sí. `enemy_infected` distingue a un infectado de un humano rival.

- **Sonido.** Cada acción hace ruido: moverse = `2 · speed · ruido_del_terreno` (correr es ruidoso, andar es sigiloso), atacar = 3, rugir = 8, disparar = 15. El nivel decae 1 por casilla; una criatura lo oye si `nivel - distancia > 0` y la distancia ≤ su `hearing`. Las percepciones de sonido apuntan al **dominante** (el más intenso).

- **Infección.** Cuando un cordyceps muerde a un humano (con `consume`), hay una probabilidad de **marcarlo**; tras una incubación, el humano **se convierte** en la especie del atacante. Un humano muerto por un cordyceps deja un **cadáver** que reanima pasados unos ticks. Así la infección se propaga por dos vías: mordida y reanimación. Estar **cobijado por un Refugio** reduce drásticamente la probabilidad de que una mordida prenda (la cuarentena protege).

- **Esporas.** El Hive mantiene contaminada su zona; las esporas **dañan a los humanos y curan a los infectados** que las pisan. Sin una fuente que las refuerce, **decaen** y se resecan. Los humanos las **esquivan** (`contaminated`); los infectados las **buscan** para curarse.

- **Cobijo y economía del Refugio.** El Refugio proyecta un suelo seguro (inmune a esporas y que **reduce mucho el riesgo de infección por mordida**) y cura a los suyos mientras tenga **provisiones**. Esas provisiones se gastan curando y criando, y se reponen cuando un Scavenger deposita su excedente con `stock`. Cierra el bucle: forrajear → abastecer → curar/criar.

- **Sigilo.** Moverse despacio (`speed 1`) hace menos ruido que correr; el terreno **Cover** oculta a quien está encima. Los Hunters lo aprovechan para cazar sin atraer a la horda, y se repliegan a Cover al huir.

- **Munición y recarga.** `shoot` gasta balas; recargar es **por facción**: los fireflies (Soldier) se rearman en el **Refugio** gastando provisiones; los hunters (Ranger), nómadas sin base, en las cajas de **Supplies**. Disparar a un infectado es mala idea —el estruendo atrae a la horda—, así que el Soldier reserva el arma para rivales humanos y melea a los infectados.

---

## Las 12 criaturas

**Cordyceps** (infectados; oyen bien, se curan en esporas, su casa es el Hive, no crían):

| Criatura | Vis/Oído | Vida | Rol |
|---|---|---|---|
| Runner | 7/8 | 40 | Veloz; muerde en manada, persigue sonido. |
| Stalker | 5/9 | 60 | Acecha en silencio y embosca de cerca. |
| Clicker | 1/8 | 90 | Ciego; caza por sonido y destroza. |
| Bloater | 3/7 | 200 | Coloso; aplasta y **asedia las estructuras** enemigas. |

**Fireflies** (humanos; se refugian, temen al infectado, su casa es el Refugio, evitan esporas):

| Criatura | Vis | Vida | Rol |
|---|---|---|---|
| Soldier | 6 | 100 | Combatiente: dispara a rivales humanos (`ammo 4`, se rearma en el Refugio) y melea a los infectados; defiende, recluta y asalta. |
| Scavenger | 6 | 70 | Forrajea Supplies y **abastece el Refugio**; rehúye el combate. |
| Scout | 8 | 60 | Centinela: ve enemigo → **ruge aviso** y corre a casa. |
| Builder | 5 | 90 | Reúne material y **amuralla** alrededor de la base; nunca pelea. |

**Hunters** (humanos nómadas; sigilo, sin refugio, se curan comiendo):

| Criatura | Vis/Oído | Vida | Rol |
|---|---|---|---|
| Raider | 5/7 | 70 | Caza rivales de cerca; esquiva a los infectados. |
| Ranger | 6/7 | 55 | Tirador (`ammo 6`): dispara, kitea, se reubica del ruido y se rearma en las Supplies al quedarse sin balas. |
| Baiter | 5/7 | 50 | Cebo viviente: ruge para arrastrar a la horda hacia los rivales. |
| Trapper | 4/7 | 90 | Siembra cepos hacia el enemigo y se retira. |

Cada criatura usa un **idioma de prioridades** (supervivencia → rol → avance → reposición) y un idioma de movimiento compartido (`approach`/`detour`/`drift`) que mira antes de pisar y deriva en vez de quedarse bloqueada.

---

## Formatos de fichero

Al arrancar se cargan, en orden: `terrains/*.te`, `objects/*.ob`, `maps/*.map`, `creatures/*.ins`. Lo que carga bien queda disponible; lo que falla se reporta con archivo y línea, y la carga continúa.

**Terreno (`.te`)** — primera línea `terrain Nombre`, luego `clave valor`:
```
terrain Grass
char .
resource_max 100
regen 2
# opcionales: move_noise, conceals (0/1), infectable (0/1), walkable (0/1)
```

**Objeto (`.ob`)**:
```
object Hive
char H
resource_max 60
spread_radius 2      # propio del Hive; el Refugio admite shelter_radius
```

**Mapa (`.map`)** — admite dos formatos. **Clásico**: la 1ª línea es el nombre, cada línea siguiente es una fila de chars del mismo ancho (un char de objeto coloca ese objeto sobre el primer terreno declarado). **Por capas** (el que usa `cuarentena.map`):
```
Cuarentena urbana
[terrain]
...filas de chars de terreno...
[objects]
...filas de chars de objeto ('-' = casilla vacía)...
```

**Criatura (`.ins`)**: ver [El lenguaje Instinct](#el-lenguaje-instinct). Ejemplo mínimo:
```
creature Wanderer
faction nomads
health 30
vision 4
lifespan 100
start:
    if enemy_dist == 1 goto fight
    move(random % 3 - 1, random % 3 - 1, 1)
    goto start
fight:
    attack(enemy_dx, enemy_dy, 10)
    goto start
```

---

## La aplicación (controles)

**Preparación:** elige mapa y especie en el panel, **clic izquierdo** para colocar una criatura, **clic derecho** sobre una para quitarla. **Play** empieza la simulación.

**Simulación:** solo controlas el tiempo — **Pausa**, **Paso** (un tick), **Reiniciar** (vuelve a preparación con las mismas criaturas), y velocidades **1× / 2× / 4×**. **Clic** en una criatura/casilla abre el **inspector** (vida, edad, visión/oído, munición, infección, posición y última acción).

| Tecla / ratón | Acción |
|---|---|
| Rueda del ratón | Zoom (centrado en el cursor). |
| Flechas o WASD | Desplazar la cámara. |
| Clic derecho + arrastrar | Desplazar la cámara (en el mapa). |
| `F11` | Alternar pantalla completa. |
| `Esc` | Salir de pantalla completa / cerrar el inspector. |
| `F` | Seguir a la criatura seleccionada con la cámara. |
| `N` | Visor de ruido (mapa de calor del sonido). |

---

## Decisiones de diseño (POO)

El proyecto se apoya en **polimorfismo**. Cinco jerarquías de objetos, cada una con su método que "sabe calcularse solo":

1. **Acciones** (`catalog/actions.py`): clase base `Action` + una subclase por acción, con `apply(...)`.
2. **Expresiones** del AST (`language/ast.py`): `Literal`/`Variable`/`UnaryOp`/`BinaryOp`/`FunctionCall`, cada una con `evaluate(ctx)`.
3. **Instrucciones** del AST: `Label`/`Assignment`/`Goto`/`ConditionalGoto`/`ActionCall`, cada una con `execute(ctx)`.
4. **Entidades del mundo** (`world/entities.py`): `Entity` → `Terrain`/`Object`/`Creature`; los objetos con comportamiento (Refugio, Hive, Corpse, Trap) redefinen `on_tick` / `project_field`.
5. **Percepciones** (`runtime/perceptions.py`): una **tabla** de nombre → función, en vez de una cadena de `if`.

Otros patrones presentes y defendibles: **Intérprete** (los nodos del AST se ejecutan a sí mismos, sin *visitor*), **Inyección de dependencias** (`EvalContext`/`ExecContext` desacoplan `language/` del mundo), **Flyweight** (cada criatura comparte su `CreatureSpecies`), **Prototype** (`clone()`, covariante en Refugio/Hive), **Factory** (los registros de acciones/funciones/objetos), **Composición sobre herencia** (las esporas y el cobijo son modificadores del terreno, no subclases) y **Null Object** (`project_field`/`on_tick` no-op por defecto). El mundo nunca hace `isinstance` para decidir comportamiento: llama métodos.

El azar sale de **un único generador con semilla**, así que una partida se puede repetir idéntica. El motor corre entero sin interfaz; la app es una capa de observación.
