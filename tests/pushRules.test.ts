import fs from 'node:fs';
import path from 'node:path';
import { beforeAll, expect, test } from '@jest/globals';

import { variantsIni } from '../client/variantsIni';

// [variant, chess960, FEN, { move: FEN after it }], written by tests/make_push_positions.py
type Case = [string, boolean, string, Record<string, string>];
const cases: Case[] = JSON.parse(fs.readFileSync(path.resolve('tests/push_positions.json'), 'utf8'));
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

let ffish: any;
let hasPushes = false;

function legalMoves(variant: string, fen: string, chess960: boolean): string[] {
    const board = new ffish.Board(variant, fen, chess960);
    try {
        return board.legalMoves().split(' ').filter(Boolean).sort();
    } finally {
        board.delete();
    }
}

beforeAll(async () => {
    const moduleNs: any = await import('ffish-es6');
    const init = moduleNs.default?.default ?? moduleNs.default ?? moduleNs;
    ffish = await init({
        wasmBinary: fs.readFileSync(path.resolve('node_modules/ffish-es6/ffish.wasm')),
        printErr: () => {},
    });
    ffish.loadVariantConfig(variantsIni);
    hasPushes = legalMoves('banzai', START, false).length === 34;
});

// The npm package has no pushes: docker/server.Dockerfile replaces it with the Banzai Chess build.
// REQUIRE_PUSH_ENGINE turns the missing engine into a failure.
test('the browser engine plays pushes like the server engine', () => {
    if (!hasPushes && !process.env.REQUIRE_PUSH_ENGINE) {
        console.warn('Skipped: ffish-es6 was built without the pushes of Banzai Chess');
        return;
    }
    for (const [variant, chess960, fen, expected] of cases) {
        expect([fen, legalMoves(variant, fen, chess960)]).toEqual([fen, Object.keys(expected).sort()]);
        const board = new ffish.Board(variant, fen, chess960);
        const before = board.fen();
        for (const [move, result] of Object.entries(expected)) {
            board.push(move);
            expect([fen, move, board.fen()]).toEqual([fen, move, result]);
            board.pop();
            expect([fen, move, board.fen()]).toEqual([fen, move, before]);
        }
        board.delete();
    }
});
