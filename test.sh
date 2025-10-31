#!/bin/bash

echo "=== Testing Distributed Notes System ==="

echo -e "\n1. Checking health of all nodes..."
curl -s http://localhost:5001/health | jq
curl -s http://localhost:5002/health | jq
curl -s http://localhost:5003/health | jq

echo -e "\n2. Adding note to node 1..."
RESPONSE=$(curl -s -X POST http://localhost:5001/notes \
  -H "Content-Type: application/json" \
  -d '{"content":"Test note from script"}')
echo $RESPONSE | jq
NOTE_ID=$(echo $RESPONSE | jq -r '.id')

echo -e "\n3. Waiting for replication..."
sleep 3

echo -e "\n4. Checking all nodes have the note..."
echo "Node 1:"
curl -s http://localhost:5001/notes | jq
echo "Node 2:"
curl -s http://localhost:5002/notes | jq
echo "Node 3:"
curl -s http://localhost:5003/notes | jq

echo -e "\n5. Testing fault tolerance - stopping node2..."
docker compose stop node2

echo -e "\n6. Adding note while node2 is down..."
curl -s -X POST http://localhost:5001/notes \
  -H "Content-Type: application/json" \
  -d '{"content":"Added during node2 outage"}' | jq

echo -e "\n7. Check queued replications..."
curl -s http://localhost:5001/health | jq

echo -e "\n8. Restarting node2..."
docker compose start node2

echo -e "\n9. Waiting 35 seconds for background sync..."
sleep 35

echo -e "\n10. Verifying node2 has all notes..."
curl -s http://localhost:5002/notes | jq

echo -e "\n=== Test Complete ==="
