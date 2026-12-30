# ![](/static/icons/banzai.svg) Banzai

_Tus propias piezas se pueden empujar por el tablero._

## Reglas

Se aplican todas las leyes del ajedrez de la FIDE, además del **empujón**.

### El empujón

* Una pieza puede mover a una casilla ocupada por una pieza propia, que se desplaza una casilla.
* La pieza que mueve sigue su movimiento normal. Las piezas de largo alcance necesitan el camino libre.
* El empujón va en la dirección de la jugada. El caballo empuja en diagonal, hacia el lado al que salta.
* La casilla a la que va la pieza empujada debe estar vacía: no se pueden empujar dos piezas a la vez.
* Reyes y peones pueden empujar y ser empujados.
* Empujar no es capturar. Nunca se puede empujar una pieza rival.

### Esquinas y bordes

* Una pieza situada en una esquina (a1, a8, h1, h8) no puede ser empujada.
* Un empujón recto no puede sacar una pieza del tablero.
* Un empujón diagonal contra el borde rebota: la pieza se desvía hacia dentro.

### Jaque

* Un empujón solo es legal si después tu rey no está en jaque. Empujar tu propio rey es una forma de moverlo.
* Un empujón puede dar jaque o jaque mate.

### Peones

* Un peón solo empuja al avanzar en línea recta, una o dos casillas.
* Un peón puede avanzar dos casillas desde su primera o segunda fila. No puede saltar sobre una pieza.
* Un peón empujado a la última fila corona **torre, alfil o caballo**, nunca dama.
* Un peón que llega a la última fila con una jugada normal corona como en el ajedrez, incluida la dama.

### Tablas por la regla de los 50 movimientos

La cuenta vuelve a empezar con una captura, una jugada de peón o una coronación. Si es otra pieza la que empuja el peón, sin que corone, la cuenta continúa.

## Notación

Un empujón se anota como una jugada normal: por ejemplo `Ke2`.
