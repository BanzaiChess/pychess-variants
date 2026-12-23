# Computer opponent: fairyfishnet + the Banzai build of Fairy-Stockfish
FROM python:3.12 AS engine
ARG FAIRY_BRANCH=banzai-aggiornato
RUN git clone --depth 1 -b $FAIRY_BRANCH https://github.com/BanzaiChess/Fairy-Stockfish.git /fairy
WORKDIR /fairy/src
RUN make -j2 build ARCH=x86-64-modern largeboards=yes && cp stockfish /usr/local/bin/banzai-stockfish

FROM python:3.12
RUN pip install --no-cache-dir "fairyfishnet==1.16.74"
COPY --from=engine /usr/local/bin/banzai-stockfish /usr/local/bin/banzai-stockfish
WORKDIR /worker
CMD ["sh", "-c", "fairyfishnet --no-conf --key \"$FISHNET_KEY\" --endpoint http://server:8080/fishnet/ --stockfish-command /usr/local/bin/banzai-stockfish --cores 1 --memory 256"]
