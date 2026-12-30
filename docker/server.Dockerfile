FROM emscripten/emsdk:3.1.10 AS ffish
ARG FAIRY_BRANCH=zero-gravity
RUN git clone --depth 1 -b $FAIRY_BRANCH https://github.com/BanzaiChess/Fairy-Stockfish.git /fairy
WORKDIR /fairy/src
RUN make -f Makefile_js build es6=yes

FROM node:24 AS frontend

WORKDIR /app

COPY package.json /app/
COPY cp2static.sh md2html.sh md2html.js esbuild.mjs tsconfig.json yarn.lock markdown.js markdown.d.ts /app/

RUN yarn install --ignore-scripts

COPY client /app/client/
COPY engine-wasm /app/engine-wasm/
COPY static /app/static/

COPY --from=ffish /fairy/tests/js/ffish.js /fairy/tests/js/ffish.wasm /app/node_modules/ffish-es6/
RUN sh ./cp2static.sh
RUN yarn prod

COPY templates /app/templates/
RUN yarn md


FROM python:3.14

COPY README.md /app/
COPY pyproject.toml /app/

WORKDIR /app

RUN pip install .
ARG FAIRY_BRANCH=zero-gravity
RUN pip install --force-reinstall --no-deps "git+https://github.com/BanzaiChess/Fairy-Stockfish.git@$FAIRY_BRANCH"

COPY lang /app/lang/
COPY server /app/server/
COPY docs /app/docs/
COPY --from=frontend /app/client /app/client/
COPY --from=frontend /app/static /app/static/
COPY --from=frontend /app/templates /app/templates/
COPY variants.ini /app/

EXPOSE 8080

CMD ["python", "server/server.py", "-a"]
