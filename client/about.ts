import { h, VNode } from 'snabbdom';

import { PyChessModel } from './types';
import { t } from './siteText';

function link(href: string, text: string): VNode {
    return h('a', { attrs: { href } }, text);
}

// A translated sentence with links: each {…} is replaced by the next link, whose text is inside the braces
function sentence(english: string, ...hrefs: string[]): (VNode | string)[] {
    return t(english)
        .split(/[{}]/)
        .map((part, i) => (i % 2 ? link(hrefs[(i - 1) / 2], part) : part));
}

export function aboutView(model: PyChessModel): VNode[] {
    return [
        h('div.about', [
            h('img.center', { attrs: { src: `${model.assetURL}/favicon/favicon-96x96.png`, alt: '' } }),
            h('h1', { attrs: { align: 'center' } }, 'Banzai Chess'),
            h('p', t('Banzai Chess is a free site to play chess variants in which pieces can be pushed.')),

            h('h2', t('The variants')),
            h('p', sentence('{Banzai}: a piece can push a piece of its own colour, moving it one square.', '/variants/banzai')),
            h('p', sentence('{Zero Gravity}: the push also moves a chain of several pieces of the same colour.', '/variants/zerogravity')),
            h('p', sentence('You can also play {classic chess}. All three variants are also available with a Chess960 starting position.', '/variants/chess')),
            h('p', sentence('You can play against other people or the computer. To try the pushes without creating a game, open the “Try it” tab on the {home page}.', '/')),

            h('h2', t('Software and credits')),
            h('p', sentence('Banzai Chess is based on {PyChess}, created by gbtami and the other contributors to the project. It is an independent site, not run by PyChess.', 'https://github.com/pychess/pychess-variants')),
            h(
                'p',
                sentence(
                    'Rules and computer use a modified version of {Fairy-Stockfish}. The connection to the computer is handled by {fairyfishnet} and the board by {chessgroundx}.',
                    'https://github.com/fairy-stockfish/Fairy-Stockfish',
                    'https://github.com/gbtami/fairyfishnet',
                    'https://github.com/gbtami/chessgroundx',
                ),
            ),
            h(
                'p',
                sentence(
                    'The code is available: {site} (AGPL-3.0 licence) and {engine} (GPL-3.0 licence).',
                    'https://github.com/BanzaiChess/pychess-variants/tree/sicurezza-admin',
                    'https://github.com/BanzaiChess/Fairy-Stockfish/tree/zero-gravity',
                ),
            ),

            h('h2', t('Information')),
            h('p', [
                link('/faq', t('Frequently asked questions')),
                ' · ',
                link('/contact', t('Contact')),
                ' · ',
                link('/privacy', t('Privacy')),
                ' · ',
                link('/terms', t('Terms of service')),
            ]),
        ]),
    ];
}
