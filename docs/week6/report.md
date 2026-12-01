
## Reflection

### Database Schema Refinements

After the initial database design in Week 4, the schema was refined to support additional functionality and improve data integrity.

The following changes were made:

- Added `unit_price` to `order_items` using PostgreSQL's `NUMERIC(10,2)` type to support accurate monetary values.
- Added a non-negative price constraint and a default value of `0.00`.
- Updated order status constraints to include the `CALLED` status.
- Added a partial index on waiting orders to improve queue retrieval performance.
- Maintained the existing relationships between orders, order items, and order status history.

The updated database structure is documented in the current `schema.md`. The original Week 4 schema documentation remains unchanged as a record of the initial design.
