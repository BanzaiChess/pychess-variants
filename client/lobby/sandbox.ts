import { t } from '../siteText';
// A free board on the home page to try the push rules: no clock, no opponent, no engine analysis.
import { h, VNode } from 'snabbdom';
import ffishModule from 'ffish-es6';
import { Chessground } from 'chessgroundx';
import * as cg from 'chessgroundx/types';

import { patch } from '../document';
import { boardSettings } from '../boardSettings';
import { moveDests, UCIMove } from '../chess';
import { VARIANTS } from '../variants';
import { variantsIni } from '../variantsIni';

const SANDBOX_VARIANTS = ['banzai', 'zerogravity'];
const PIECE_NAMES: Record<string, string> = { q: 'Queen', r: 'Rook', b: 'Bishop', n: 'Knight' };

let engine: Promise<any> | undefined;

function loadEngine(): Promise<any> {
    if (!engine) {
        // Same cache busting as the rest of the site, so the .wasm matches the JS bundle
        const script = document.querySelector<HTMLScriptElement>('script[src*="/static/pychess-variants.js"]');
        const version = script ? new URL(script.src, window.location.href).search : '';
        engine = new Promise(resolve => {
            ffishModule({
                locateFile: (path: string, prefix: string) =>
                    path.endsWith('.wasm') ? `/static/${path}${version}` : prefix + path,
            }).then((module: any) => {
                module.loadVariantConfig(variantsIni);
                // wrapped: the module object itself must not be treated as a promise
                resolve({ module });
            });
        });
    }
    return engine;
}

class Sandbox {
    private variantName = SANDBOX_VARIANTS[0];
    private board: any;
    private ground: ReturnType<typeof Chessground> | undefined;
    private moves: { uci: string; san: string }[] = [];
    private choices: string[] = [];
    private panel: VNode | Element;

    constructor(
        private ffish: any,
        boardElement: HTMLElement,
        panelElement: Element,
    ) {
        const variant = VARIANTS[this.variantName];
        this.board = new ffish.Board(this.variantName);
        boardSettings.updateScopedBoardStyle(variant, boardElement);
        boardSettings.updateScopedPieceStyle(variant, boardElement, this.board.fen());
        this.ground = Chessground(boardElement, {
            fen: this.board.fen(),
            dimensions: variant.board.dimensions,
            coordinates: true,
            movable: {
                free: false,
                events: { after: (orig: cg.Orig, dest: cg.Key) => this.onMove(orig, dest) },
            },
        });
        panelElement.textContent = ''; // remove "Loading…", snabbdom would keep it
        this.panel = panelElement;
        this.update();
    }

    private legalMoves(): string[] {
        return this.board.legalMoves().split(' ').filter(Boolean);
    }

    private onMove(orig: cg.Orig, dest: cg.Key) {
        const candidates = this.legalMoves().filter(move => move.slice(0, 4) === orig + dest);
        if (candidates.length === 1) {
            this.play(candidates[0]);
        } else {
            // more than one legal move with these squares: a promotion, ask which piece
            this.choices = candidates;
            this.renderPanel();
        }
    }

    private play(uci: string) {
        const san = this.board.sanMove(uci);
        if (this.board.push(uci)) this.moves.push({ uci, san });
        this.choices = [];
        this.update();
    }

    private back() {
        if (this.choices.length === 0 && this.moves.length > 0) {
            this.board.pop();
            this.moves.pop();
        }
        this.choices = [];
        this.update();
    }

    private restart() {
        this.board.reset();
        this.moves = [];
        this.choices = [];
        this.update();
    }

    private select(name: string) {
        if (name === this.variantName) return;
        this.variantName = name;
        this.board.delete();
        this.board = new this.ffish.Board(name);
        this.moves = [];
        this.choices = [];
        this.update();
    }

    // The engine's position is the truth: this also shows the pieces that were pushed
    private update() {
        const color: cg.Color = this.board.turn() ? 'white' : 'black';
        const last = this.moves[this.moves.length - 1]?.uci;
        this.ground?.set({
            fen: this.board.fen(),
            turnColor: color,
            check: this.board.isCheck(),
            lastMove: last ? ([last.slice(0, 2), last.slice(2, 4)] as cg.Key[]) : undefined,
            movable: {
                color: color,
                dests: moveDests(this.legalMoves() as UCIMove[], false, this.ground.state.boardState.pieces, color),
            },
        });
        this.renderPanel();
    }

    private status(): string {
        const white = this.board.turn();
        if (this.legalMoves().length === 0) {
            if (!this.board.isCheck()) return t('Stalemate');
            return t(white ? 'Checkmate: Black wins' : 'Checkmate: White wins');
        }
        return t(white ? 'White to move' : 'Black to move');
    }

    private renderPanel() {
        const rows: VNode[] = [];
        for (let i = 0; i < this.moves.length; i += 2) {
            rows.push(
                h('li', [
                    h('span.num', `${i / 2 + 1}.`),
                    h('span', this.moves[i].san),
                    h('span', this.moves[i + 1]?.san ?? ''),
                ]),
            );
        }
        const promotion = this.choices.map(uci =>
            h('button', { on: { click: () => this.play(uci) } }, t(PIECE_NAMES[uci.slice(4)] ?? uci)),
        );

        this.panel = patch(
            this.panel,
            h('div.sandbox-panel', [
                h(
                    'div.sandbox-row',
                    SANDBOX_VARIANTS.map(name =>
                        h(
                            'button',
                            {
                                class: { active: name === this.variantName },
                                attrs: { 'aria-pressed': String(name === this.variantName) },
                                on: { click: () => this.select(name) },
                            },
                            VARIANTS[name].displayName(),
                        ),
                    ),
                ),
                h('p.sandbox-status', this.status()),
                this.choices.length > 0 ? h('div.sandbox-row', [h('span', t('Promote to:')), ...promotion]) : h('div'),
                h(
                    'ol.sandbox-moves',
                    {
                        hook: {
                            postpatch: (_old: VNode, vnode: VNode) => {
                                const list = vnode.elm as HTMLElement;
                                list.scrollTop = list.scrollHeight;
                            },
                        },
                    },
                    rows,
                ),
                h('div.sandbox-row', [
                    h('button', { on: { click: () => this.back() } }, t('Take back')),
                    h('button', { on: { click: () => this.restart() } }, t('Restart')),
                ]),
            ]),
        );
    }
}

export function sandboxPanel(): VNode {
    const variant = VARIANTS[SANDBOX_VARIANTS[0]];
    return h(
        'div#panel-container.banzai-sandbox',
        {
            hook: {
                insert: (vnode: VNode) => {
                    const container = vnode.elm as HTMLElement;
                    const boardElement = container.querySelector('.cg-wrap') as HTMLElement;
                    const panelElement = container.querySelector('.sandbox-panel') as HTMLElement;
                    void loadEngine().then(
                        ({ module }) => new Sandbox(module, boardElement, panelElement),
                    );
                },
            },
        },
        [
            h(`selection#mainboard.${variant.boardFamily}.${variant.pieceFamily}.${variant.ui.boardMark}`, [
                h(`div.cg-wrap.${variant.board.cg}`),
            ]),
            h('div.sandbox-panel', t('Loading…')),
        ],
    );
}
