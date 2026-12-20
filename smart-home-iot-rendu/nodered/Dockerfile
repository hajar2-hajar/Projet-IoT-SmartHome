FROM nodered/node-red:latest
RUN npm install --no-audit --no-fund node-red-contrib-postgresql @flowfuse/node-red-dashboard bcryptjs
COPY --chown=node-red:node-red flows.json /data/flows.json
COPY --chown=node-red:node-red flows_cred.json /data/flows_cred.json