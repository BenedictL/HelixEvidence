FROM n8nio/n8n:latest

USER root

# Install jq just in case we need it for future debug, though n8n CLI handles import


# Copy the custom entrypoint script
COPY docker-entrypoint.sh /docker-entrypoint-custom.sh
RUN chmod +x /docker-entrypoint-custom.sh

# Note: We don't copy HBB.json here because we want to mount it or copy it from build context
# But for "permanent in file", better to COPY it.
COPY HBB.json /data/HBB.json

USER node

ENTRYPOINT ["/docker-entrypoint-custom.sh"]
