curl localhost:5000 ; echo

sleep 3

curl localhost:5000/get-pods | jq
