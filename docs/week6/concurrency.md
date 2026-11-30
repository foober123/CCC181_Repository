## Concurrency Test

## Screenshots

Terminal A `FOR UPDATE`:
![terminal_A_fu](screenshots/terminal_A_for_update.png)

Terminal B `FOR UPDATE`:
![terminal_B_fu](screenshots/terminal_B_for_update.png)

Terminal A `FOR UPDATE SKIP LOCKED`:
![terminal_A_fusl](screenshots/terminal_A_for_update_skip_locked.png)

Terminal B `FOR UPDATE SKIP LOCKED`:
![terminal_B_fusl](screenshots/terminal_B_for_update_skip_locked.png)

## Table
| Test                     | Terminal A                                       | Terminal B                                                               | Result                                             |
| ----                     | ---                                              | ---                                                                      | ---                                                |
| `FOR UPDATE`             | Selected and locked the oldest waiting order.    | Waited until Terminal A committed, then selected the same order.         | Confirmed row locking.                             |
| `FOR UPDATE SKIP LOCKED` | Selected and locked the available waiting order. | Returned 0 rows because no other unlocked waiting orders were available. | Confirmed locked rows are skipped without waiting. |

## Description
Race condition happens when 2 staff click call next at nearly the same time. Both attempt to retrieve the oldest waiting order. To prevent this, the application uses PostgreSQL's `FOR UPDATE SKIP LOCKED` through SQLAlchemy's `with_for_update(skip_locked=True)`. This locks the selected order and allows another transaction to skip it and select a different available order.
