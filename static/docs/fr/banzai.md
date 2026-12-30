# ![](/static/icons/banzai.svg) Banzai

_Vos propres pièces peuvent être poussées sur l’échiquier._

## Règles

Toutes les règles des échecs de la FIDE s’appliquent, avec en plus la **poussée**.

### La poussée

* Une pièce peut aller sur une case occupée par une pièce de sa couleur, qui est poussée d’une case.
* La pièce jouée suit son déplacement normal. Les pièces à longue portée ont besoin d’un chemin libre.
* La poussée suit la direction du coup. Le cavalier pousse en diagonale, du côté vers lequel il saute.
* La case d’arrivée de la pièce poussée doit être vide : on ne pousse pas deux pièces à la fois.
* Rois et pions peuvent pousser et être poussés.
* Pousser n’est pas capturer. On ne peut jamais pousser une pièce adverse.

### Coins et bords

* Une pièce placée dans un coin (a1, a8, h1, h8) ne peut pas être poussée.
* Une poussée droite ne peut pas faire sortir une pièce de l’échiquier.
* Une poussée diagonale contre le bord rebondit : la pièce est renvoyée vers l’intérieur.

### Échec

* Une poussée n’est légale que si votre roi n’est pas en échec après le coup. Pousser son propre roi est une façon de le déplacer.
* Une poussée peut donner échec ou mat.

### Pions

* Un pion ne pousse qu’en avançant tout droit, d’une ou deux cases.
* Un pion peut avancer de deux cases depuis sa première ou sa deuxième rangée. Il ne peut pas sauter une pièce.
* Un pion poussé sur la dernière rangée est promu en **tour, fou ou cavalier**, jamais en dame.
* Un pion qui atteint la dernière rangée par un coup normal est promu comme aux échecs, dame comprise.

### Nulle par la règle des 50 coups

Le décompte repart à zéro après une capture, un coup de pion ou une promotion. Si c’est une autre pièce qui pousse le pion, sans le promouvoir, le décompte continue.

## Notation

Une poussée s’écrit comme un coup ordinaire : par exemple `Ke2`.
