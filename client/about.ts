import { h, VNode } from 'snabbdom';

import { PyChessModel } from './types';

function link(href: string, text: string): VNode {
    return h('a', { attrs: { href } }, text);
}

export function aboutView(model: PyChessModel): VNode[] {
    return [
        h('div.about', [
            h('img.center', { attrs: { src: `${model.assetURL}/favicon/favicon-96x96.png`, alt: '' } }),
            h('h1', { attrs: { align: 'center' } }, 'Banzai Chess'),
            h('p', 'Banzai Chess è un sito gratuito per giocare a varianti degli scacchi in cui i pezzi si possono spingere.'),

            h('h2', 'Le varianti'),
            h('p', [
                link('/variants/banzai', 'Banzai'),
                ': un pezzo può spingere un pezzo del proprio colore, spostandolo di una casa.',
            ]),
            h('p', [
                link('/variants/zerogravity', 'Zero Gravity'),
                ': la spinta muove a catena anche più pezzi dello stesso colore.',
            ]),
            h('p', [
                'Si possono giocare anche gli ',
                link('/variants/chess', 'scacchi classici'),
                '. Tutte e tre le varianti sono disponibili anche con posizione iniziale Chess960.',
            ]),
            h('p', [
                'Puoi giocare contro altre persone o contro il computer. Per provare le spinte senza creare una partita, apri la scheda “Try it” nella ',
                link('/', 'home'),
                '.',
            ]),

            h('h2', 'Software e crediti'),
            h('p', [
                'Banzai Chess si basa su ',
                link('https://github.com/pychess/pychess-variants', 'PyChess'),
                ', creato da gbtami e dagli altri collaboratori del progetto. È un sito indipendente, non gestito da PyChess.',
            ]),
            h('p', [
                'Regole e computer usano una versione modificata di ',
                link('https://github.com/fairy-stockfish/Fairy-Stockfish', 'Fairy-Stockfish'),
                '. Il collegamento con il computer è affidato a ',
                link('https://github.com/gbtami/fairyfishnet', 'fairyfishnet'),
                ' e la scacchiera a ',
                link('https://github.com/gbtami/chessgroundx', 'chessgroundx'),
                '.',
            ]),
            h('p', [
                'Il codice è disponibile: ',
                link('https://github.com/BanzaiChess/pychess-variants/tree/Banzai-Rules', 'sito'),
                ' (licenza AGPL-3.0) e ',
                link('https://github.com/BanzaiChess/Fairy-Stockfish/tree/zero-gravity', 'motore'),
                ' (licenza GPL-3.0).',
            ]),

            h('h2', 'Informazioni'),
            h('p', [
                link('/faq', 'Domande frequenti'),
                ' · ',
                link('/contact', 'Contatti'),
                ' · ',
                link('/privacy', 'Privacy'),
                ' · ',
                link('/terms', 'Termini di servizio'),
            ]),
        ]),
    ];
}
