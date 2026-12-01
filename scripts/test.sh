#!/bin/bash

BASE_URL="http://127.0.0.1:5000/api/v1"
PASS=0
FAIL=0
ORDER_ID=""

test_status() {
    name="$1"
    expected="$2"
    shift 2

    actual=$(curl -s -o /tmp/api_response.json -w "%{http_code}" "$@")

    if [ "$actual" = "$expected" ]; then
        echo "PASS: $name ($actual)"
        PASS=$((PASS + 1))
    else
        echo "FAIL: $name (expected $expected, got $actual)"
        cat /tmp/api_response.json
        FAIL=$((FAIL + 1))
    fi
}

echo "=== API TESTS ==="

# 1. List orders
test_status "List orders" 200 "$BASE_URL/orders"

# 2. Invalid status
test_status "Invalid status" 400 "$BASE_URL/orders?status=INVALID"

# 3. Create order
curl -s -D /tmp/api_headers.txt \
    -o /tmp/api_response.json \
    -X POST "$BASE_URL/orders" \
    -H "Content-Type: application/json" \
    -d '{
        "customer_name": "API Test",
        "order_type": "DELIVERY",
        "address": "Test Street",
        "items": [
            {"product_name": "Cola", "quantity": 2}
        ]
    }'

STATUS=$(awk 'toupper($1) ~ /^HTTP/ {code=$2} END {print code}' /tmp/api_headers.txt)

if [ "$STATUS" = "201" ]; then
    echo "PASS: Create order (201)"
    PASS=$((PASS + 1))
    ORDER_ID=$(python -c "import json; print(json.load(open('/tmp/api_response.json'))['id'])")
else
    echo "FAIL: Create order (expected 201, got $STATUS)"
    FAIL=$((FAIL + 1))
fi

# 4. Invalid order data
test_status "Invalid order data" 422 \
    -X POST "$BASE_URL/orders" \
    -H "Content-Type: application/json" \
    -d '{"customer_name":"","order_type":"INVALID","items":[]}'

# 5. Invalid JSON
test_status "Non-JSON body" 400 \
    -X POST "$BASE_URL/orders" \
    -H "Content-Type: application/json" \
    -d 'not-json'

if [ -n "$ORDER_ID" ]; then

    # 6. Read created order
    test_status "Read order" 200 "$BASE_URL/orders/$ORDER_ID"

    # 7. Invalid status transition
    test_status "Invalid status transition" 409 \
        -X PATCH "$BASE_URL/orders/$ORDER_ID" \
        -H "Content-Type: application/json" \
        -d '{"status":"COMPLETE"}'

    # 8. Call next
    test_status "Call next" 200 \
        -X POST "$BASE_URL/orders/call-next"

    # 9. Delete order
    test_status "Delete order" 204 \
        -X DELETE "$BASE_URL/orders/$ORDER_ID"

    # 10. Read deleted order
    test_status "Read deleted order" 404 \
        "$BASE_URL/orders/$ORDER_ID"

fi

echo ""
echo "=== RESULTS ==="
echo "Passed: $PASS"
echo "Failed: $FAIL"
