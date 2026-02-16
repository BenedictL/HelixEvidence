#!/bin/sh

echo "Importing HBB Workflow..."
n8n import:workflow --input=/data/HBB.json

echo "Starting n8n..."
exec /docker-entrypoint.sh "$@"
