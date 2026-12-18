# Disposable hardening candidate for the F01 PostgreSQL 17.12 image.
# The official PostgreSQL entrypoint is preserved; only its upstream gosu
# binary is rebuilt from the pinned upstream release using a patched Go toolchain.
FROM --platform=$BUILDPLATFORM golang:1.27.5-alpine3.25@sha256:116c17d8c68fa18fe4d06e6701246279c4640780f2b45d91282fa33b3bc8e3b1 AS gosu-build
ARG TARGETARCH
ADD --checksum=sha256:2b70da8a5480fafedc16bb1fc91b572f064d03df736cbd91a616af2f1b66ab51 \
    https://codeload.github.com/tianon/gosu/tar.gz/29b939aa5bd4dc588af765b8248f6e39150d2565 \
    /tmp/gosu-source.tar.gz
RUN mkdir /src \
    && tar -xzf /tmp/gosu-source.tar.gz --strip-components=1 -C /src \
    && cd /src \
    && mkdir -p /out \
    && go mod download \
    && go mod verify \
    && CGO_ENABLED=0 GOOS=linux GOARCH=${TARGETARCH} go build -trimpath -buildvcs=false -ldflags="-s -w" -o /out/gosu .

FROM postgres:17-alpine3.25@sha256:69bacad2d537e24ac7f3e54cf875c3f0c2e8a985a40db3f63d27ab777748cd67
COPY --from=gosu-build /out/gosu /usr/local/bin/gosu
RUN gosu --version && gosu nobody true && gosu nobody id -u | grep -qx 65534
