# Box image for Node / Expo repos (scripts/box.sh builds it once per change of this file).
# Pinned: bump the tag and the digest together, deliberately, after the release is two weeks old.
FROM node:22.23.3-bookworm-slim@sha256:3ed98443660ff48413b5af19ecefce3b9d50845a901a43420d47cc63a9fddbe9
LABEL factory.box="node" factory.uid="1000"
RUN corepack enable pnpm yarn && mkdir -p /work/node_modules /cache && chown -R node:node /work /cache
USER node
ENV HOME=/home/node CI=1 COREPACK_HOME=/cache/corepack COREPACK_ENABLE_DOWNLOAD_PROMPT=0 \
    npm_config_cache=/cache/npm npm_config_store_dir=/cache/pnpm-store npm_config_update_notifier=false \
    npm_config_fund=false EXPO_NO_TELEMETRY=1 NEXT_TELEMETRY_DISABLED=1 PATH=/work/node_modules/.bin:$PATH
WORKDIR /work
