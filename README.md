# SmartHomeHub · Python web application

**Application development and portfolio maintenance · Rahul Lakhera**

I built the browser interface for an IoT management system in NJIT's CS 631 course. A customer can have several hubs, each with devices, subscriptions and automation rules.

The app exposes these relationships through forms, customer filters, database validation and seven reports.

[Application source](webapp.py) · [Interface checks](verify.py) · [Original team project](https://github.com/joshuageorge03/Cs631-Project)

## Preview without installing Python

Download [the offline preview](docs/preview.html) using GitHub’s **Download raw file** button and open it in a browser.

It includes a read-only copy of the dashboard, seven report results and the database validation screen. All sample records are synthetic. To edit records, follow the local setup below.

| Customers | Connected hubs | Devices | Automation rules | Readings | Events |
|---:|---:|---:|---:|---:|---:|
| 8 | 12 | 24 | 10 | 60 | 226 |

## What I built

- Browser forms for managing devices, events, readings, customers, plans and automation rules.

- A customer filter that maps a customer to the rules attached to their hubs. The handler accepts both `CID` and `cid`.

- Reporting and validation screens that call the shared Python and SQLite layer. Edits use the same transactional checks as the command-line interface.

## How a saved change reaches SQLite

```mermaid
flowchart TD
    A["Browser form on localhost"] --> B["Python request handler"]
    B --> C["Start a SQLite transaction"]
    C --> D["Apply edit and related changes"]
    D --> E{"Foreign keys and business rules hold?"}
    E -->|Yes| F["Commit and show the updated view"]
    E -->|No| G["Roll back and explain the failed rule"]
```

For example, deleting a customer's last hub would leave that customer without a home.

SQLite can apply the foreign key cascades, but the application still checks the final relationships before committing. If the check fails, the transaction restores the hub and its associated records.

## Run locally

Python 3.10+ with the standard `sqlite3` module is sufficient. Open a terminal in this directory.

A fresh checkout needs the original team's database module and SQL scripts.

Clone the dependency once, then check out the revision used to test this app. If you already have this revision under `team-source/`, skip this step.

```bash
git clone https://github.com/joshuageorge03/Cs631-Project.git team-source
git -C team-source checkout --detach 9725745de7a811465f56d309922c806ab64b9f1c
```

Run the application in a local browser.

```bash
python3 webapp.py --port 0
```

The first launch creates a local SQLite database from the synthetic seed data. The app binds to the loopback interface.

It is designed for a local demonstration. Press Ctrl+C in the terminal to stop.

## A two-minute walkthrough

1. Open **Rules**. Filter for customer 1, then customer 8. The seed data returns two rules for the first selection and none for the second.

2. Open **Devices** and inspect a device's events and readings. Their identifiers are scoped to the device.

3. Open **Reports** and inspect the busiest device and monthly customer costs. Expand **Show report SQL** to see the underlying query.

4. Open **Database validation** to inspect all 14 relations and the foreign-key and business-rule checks.

## Verification

```bash
python3 verify.py
```

Five integration tests start a temporary database and a local server. They check **14 relations, seven report pages, 16 customer-filter requests**, a plan's create/update/delete cycle and the rollback of a last-hub deletion. They leave your demonstration data untouched.

I also checked this app against the 58 tests in the original course submission. Those tests are separate from the five checks included here.

## Project origin

The original SmartHomeHub project was completed by Rahul Lakhera, Joshua George and Isa Muhammad Ali.

This portfolio edition focuses on my application work. The [course repository](https://github.com/joshuageorge03/Cs631-Project/tree/9725745de7a811465f56d309922c806ab64b9f1c/SmartHomeHub_D3) provides the shared database implementation and SQL.

The local `team-source/` directory is excluded from version control. The interface uses a separate local data directory so a demonstration does not change the original sample database.
