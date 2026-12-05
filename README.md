# COSC 310 Group 16

> Team name: Todos

## Required Python version

Python `3.13.0`

## Docker

After building or loading the images, start from the repository root:

```powershell
docker compose up -d
```

See [M3 deployment instructions](docs/milestone3/README.md) for loading
the supplied images, demo accounts, persistent data, and testing.

The Python setup below is for running the application without Docker.

## Setup instructions

Clone repo to location of your choice.

Create your Virtual Environement.
From project root:

```powershell
python -m venv .venv
```

### Virtual-environment instructions
Always keep your VE active unless you need it to be deactivated for whatever reason.

Activate your virtual environment:

```powershell
.venv\Scripts\Activate.ps1
```

Deactivate your virtual environment:

```powershell
deactivate
```

### Dependency installation

With your VE active:

```powershell
pip install -r requirements.txt
```

When adding a dependency, make sure to update the `requirements.txt` before pushing:

```powershell
pip freeze > requirements.txt
```

## Running the Application

In the root directory:

```powershell
uvicorn app.main:app --reload 
```
Open `http://127.0.0.1:8000/` in your browser to access the application.

Press `Ctrl+C` to exit the application.

## API endpoint paths:
| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Check whether the API is running |
| `GET` | `/restaurants` | Get restaurants; optionally filter by `search` and/or `cuisine` |
| `GET` | `/restaurants/{restaurant_id}` | Get one restaurant by ID |
| `GET` | `/restaurants/{restaurant_id}/menu` | Get a restaurant menu |
| `GET` | `/restaurants/{restaurant_id}/menu/{item_id}` | Get one menu item |
| `POST` | `/customers/register` | Register a customer |
| `POST` | `/customers/login` | Log in and receive a bearer token |
| `GET` | `/customers/me` | Get the authenticated customer |
| `PATCH` | `/customers/me` | Update the customer profile |
| `DELETE` | `/customers/me` | Deactivate the customer account |
| `GET` | `/cart` | Get the current cart |
| `POST` | `/cart/items` | Add an item to the cart |
| `PUT` | `/cart/items/{item_id}` | Update an item quantity |
| `DELETE` | `/cart/items/{item_id}` | Remove an item from the cart |
| `DELETE` | `/cart` | Clear the cart |
| `POST` | `/checkout` | Create an order from the cart |
| `GET` | `/orders` | List the customer's orders |
| `GET` | `/orders/{order_id}` | Get one of the customer's orders |
| `PATCH` | `/orders/{order_id}/status` | Admin: progress an order through its allowed states |
| `POST` | `/orders/{order_id}/cancel` | Cancel an eligible order belonging to the signed-in user |
| `POST` | `/orders/{order_id}/delivery` | Create a delivery for a ready order; admin only |
| `GET` | `/orders/{order_id}/delivery` | Get delivery information; order owner or admin |
| `PATCH` | `/orders/{order_id}/delivery/driver` | Assign a driver before dispatch; admin only |
| `PATCH` | `/orders/{order_id}/delivery/status` | Dispatch or complete delivery and update the order; admin only |
| `POST` | `/restaurants` | Create a restaurant; admin only |
| `PUT` | `/restaurants/{restaurant_id}` | Update a restaurant; admin only |
| `POST` | `/restaurants/{restaurant_id}/menu` | Add a menu item; admin only |
| `PUT` | `/restaurants/{restaurant_id}/menu/{item_id}` | Update a menu item; admin only |
| `GET` | `/reports/revenue` | Delivered-order revenue grouped by restaurant; admin only |
| `GET` | `/reports/top-items` | Item quantities across non-cancelled orders; admin only |
| `GET` | `/reports/order-counts` | Order counts grouped by status; admin only |

Protected endpoints require a bearer token. To receive one, login with valid credentials 
and a token will be included in the response body.

## /docs path:
    http://127.0.0.1:8000/docs

## Location of representative data

The M3 Docker deployment uses:

```text
docs/milestone3/data/restaurants.json
docs/milestone3/data/items.json
docs/milestone3/data/commerce.json
```

These files are mounted into the backend container and updated during use.
Local Python development uses the separate data/ directory.

## How to run tests:
```powershell
python -m pytest -v
```

## Repository Structure

```text
.
├── .github/workflows/tests.yml       # CI test workflow
├── app/                              # FastAPI application
│   ├── api/routes/
│   │   ├── auth_router.py
│   │   ├── cart_router.py
│   │   ├── customer_router.py
│   │   ├── delivery_router.py
│   │   ├── item_router.py
│   │   ├── order_router.py
│   │   ├── report_router.py
│   │   └── restaurant_router.py
│   ├── core/
│   │   ├── auth.py
│   │   └── config.py
│   ├── repositories/
│   │   ├── commerce_repository.py
│   │   ├── item_repository.py
│   │   ├── json_storage.py
│   │   └── restaurant_repository.py
│   ├── schemas/
│   │   ├── authorization.py
│   │   ├── cart.py
│   │   ├── cuisine.py
│   │   ├── customer.py
│   │   ├── delivery.py
│   │   ├── item.py
│   │   ├── item_category.py
│   │   ├── order.py
│   │   ├── report.py
│   │   └── restaurant.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── cart_service.py
│   │   ├── commerce_services.py
│   │   ├── customer_service.py
│   │   ├── delivery_service.py
│   │   ├── item_service.py
│   │   ├── order_service.py
│   │   ├── report_service.py
│   │   ├── restaurant_service.py
│   │   └── util.py
│   └── main.py
├── data/                             # Local Python development data
│   ├── items.json
│   └── restaurants.json
├── docs/
│   ├── M2 Log.md
│   ├── M3_log.md
│   ├── PROVENANCE.md
│   └── milestone3/
│       ├── backend/Dockerfile
│       ├── data/                     # Persistent M3 Docker data
│       │   ├── commerce.json
│       │   ├── items.json
│       │   └── restaurants.json
│       ├── frontend/
│       │   ├── Dockerfile
│       │   └── nginx.conf
│       ├── create_demo_data.py
│       ├── docker-compose.yml
│       ├── README.md
│       └── reporting.md
├── scrum/team-agreement.md
├── tests/                            # API, workflow, persistence, and report tests
│   ├── conftest.py
│   ├── test_checkout.py
│   ├── test_commerce_m2.py
│   ├── test_commerce_repository.py
│   ├── test_delivery_api.py
│   ├── test_json_storage.py
│   ├── test_m2_api_integration.py
│   ├── test_main.py
│   ├── test_order_lifecycle.py
│   ├── test_reports.py
│   └── test_shared_authentication.py
├── web/                              # Static frontend pages
│   ├── index.html
│   ├── m2.html
│   ├── reports.html
│   └── restaurant.html
├── .dockerignore
├── .gitignore
├── compose.yaml                      # Root Compose entry point
├── requirements.txt
└── README.md
```


## Milestone 2

For M2, we worked on connecting the different parts of our food ordering system so customers can actually go through the ordering process.

Users can create an account, log in, browse restaurants, add food to their cart, and place an order. They can also change item quantities, remove items, and check their previous orders.

We kept the cart limited to one restaurant at a time to make checkout easier to handle. The backend also checks things like item availability and whether a restaurant is open before creating an order.

### How to run it

Install the dependencies and start the server from the project folder:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Once the server is running, you can open:

- `http://127.0.0.1:8000/` for the restaurant page
- `http://127.0.0.1:8000/m2.html` for the ordering page
- `http://127.0.0.1:8000/docs` for the API endpoints

### Testing

To run the tests:

```powershell
python -m pytest -q
```

## Milestone 3 — Reporting

Open http://127.0.0.1:8000/reports.html and sign in with an existing
admin account. The restaurant homepage also links to Admin Reports.

### Delivery management

Open http://localhost:8080/m2.html to use the delivery-management frontend.
Sign in with an existing admin account (shown at beginning of document) to
show the Order management and Delivery management controls.
Customer accounts can place and view orders,
but cannot create deliveries, assign drivers, or update delivery progress.

To manage a delivery:

1. Progress the order through `confirmed`, `preparing`, and `ready`.
2. Enter the order ID and select Create delivery.
3. Enter a driver ID and select Assign driver.
4. Select Mark out for delivery, then Complete delivery.
5. Retrieve delivery to inspect the current delivery record.

Reports include:
- Revenue grouped by restaurant, counting delivered orders only.
- Most-ordered items, counting quantities across non-cancelled orders.
- Order counts grouped by status, including cancelled orders.

Reports calculate results from saved order snapshots without modifying
data or looking up current menu prices. Empty results display
"No data to report." Revenue remains empty until delivered orders exist.

Calculation rules and tie handling are documented in
[Reporting API](docs/milestone3/reporting.md).

Run the reporting tests:

```powershell
python -m pytest tests/test_reports.py -v
```
