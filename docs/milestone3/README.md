## Docker deployment for M3

Use the assessed Git tag or commit listed in the submission PDF.
Place frontend-m3.tar and backend-m3.tar in the repository root.

With Docker running in Linux-container mode, run from the repository root:

```powershell
docker image load -i frontend-m3.tar
docker image load -i backend-m3.tar
docker compose up -d --no-build --pull never
docker compose ps
```

Open http://localhost:8080/ to access the application.

No host Python installation or image rebuilding is required.

See [M3 deployment instructions](docs/milestone3/README.md)
for demonstration accounts, complete workflow instructions, and testing.

## Access
- Restaurant page: http://localhost:8080/
- Ordering page: http://localhost:8080/m2.html
- API documentation: http://localhost:8000/docs
- Health through the frontend proxy: http://localhost:8080/health

## Demo accounts
| Role | Email | Password |
|---|---|---|
| Customer | testcart03@example.com | Test123456! |
| Admin | admin@example.com | Admin123456! |

Quick Test Login uses the customer account.

## Verify the complete workflow

1. Open http://localhost:8080/m2.html and sign in with the customer demo account.
2. Select a restaurant, add an item, and check out.
3. Confirm the cart is empty and the order appears in My orders. Record its ID and total.
4. Open http://localhost:8080/docs.
5. Use POST /customers/login with the admin demo credentials.
6. Copy the returned access_token into Authorize.
7. Use PATCH /orders/{order_id}/status to progress the order through:
   confirmed → preparing → ready.
8. Use POST /orders/{order_id}/delivery to create its delivery.
9. Use PATCH /orders/{order_id}/delivery/driver with:
   {"driver_id": "driver-1"}
10. Use PATCH /orders/{order_id}/delivery/status first with:
    {"status": "out_for_delivery"}
    and then:
    {"status": "delivered"}
11. Refresh the customer's My orders page and confirm the order is delivered.
12. Check GET /reports/revenue, GET /reports/top-items, and
    GET /reports/order-counts. Restaurant revenue should include the
    delivered order's total.

Reporting frontend: http://localhost:8080/reports.html

## Required exception checks

- Add an item to a cart, then use the admin menu-update endpoint to mark it unavailable. Checkout should reject it and preserve the cart.
- Change a menu price after adding the item to a cart. Checkout should use the updated price - previously saved orders should remain unchanged.
- Change the customer's address. New orders should use the new address - existing orders should retain their original address.
- Cancel an order while created or confirmed using POST /orders/{order_id}/cancel as its customer. Cancellation after preparation and invalid order-state transitions should be rejected.

Restore changed menu values after these checks.

## Automated tests

Run the regression suite inside the backend container:

```powershell
docker compose exec backend python -m pytest -q
```

Tests use isolated data and include checkout validation, historical
snapshots, lifecycle transitions, delivery consistency, reporting,
authorization, and simulated persistence failures.

## Persistent data
Docker uses docs/milestone3/data, mounted at /app/data inside the backend.
Accounts, carts, and orders remain after containers are removed and recreated.

Login sessions are held in memory. Sign in again after restarting the backend.

## Roles and persistence

Customers manage their own profiles, carts, and orders, cancel eligible
orders, and retrieve their own delivery information.

Admins manage restaurants and menus, progress orders, manage deliveries,
and access reports.

New orders preserve the restaurant name, item names, quantities, prices,
totals, and delivery address captured at checkout. Later changes to
current resources do not rewrite those snapshots. Older orders may lack
a restaurant-name snapshot.

Checkout saves the order and clears the cart through one atomic
replacement of commerce.json. Delivery progress saves the delivery and
order statuses together. Failed replacement leaves the previous file intact.

Persistence locking applies within one backend process; the supplied
deployment runs one Uvicorn worker. Restaurant, menu, and commerce files
are separate and do not share a database transaction.

## Stop
From the repository root:

```powershell
docker compose down
```

The mounted data files remain on disk.

## Build and export images
For development:

```powershell
docker compose up --build -d
```

Before final submission, build and test both images from the final assessed
M3 commit. Update demonstration data and credentials for all implemented roles.

Export the images:

```powershell
docker image save -o frontend-m3.tar cosc310-group16-frontend:m3
docker image save -o backend-m3.tar cosc310-group16-backend:m3
```