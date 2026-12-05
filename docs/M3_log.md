# M3 Order Lifecycle

## Implemented behaviour
- Admins progress orders: created → confirmed → preparing → ready.
- Order owners can cancel orders while created or confirmed.
- Invalid transitions return 409 without changing saved data.
- Cancelled orders remain retrievable with their original transaction details.
- The frontend provides cancellation buttons and admin progression controls.

These state names and the cancellation cutoff are project design choices.

## Design decision
Allowed transitions are defined in one table in OrderService.
The backend checks transitions before saving, regardless of which client
sends the request.

This makes the rules explicit and easy to test. The trade-off is that
changing the workflow requires corresponding code and test updates.

## Validation
- 20 order-lifecycle tests passed.
- Full test suite: 71 passed.
- Manual UI testing confirmed cancellation, progression to ready,
  rejection of a backward transition, and retained order history.

## Integration boundary
Progression currently uses the existing admin role.
Restaurant-user permissions require coordination with the team's role design.

Delivery creation, driver assignment, and transitions to out_for_delivery
and delivered belong to the delivery workflow. This status endpoint does
not permit those delivery transitions.