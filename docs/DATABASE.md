# 🗄️ PingRadar Database Design

## Overview

PingRadar uses a relational database managed through Django ORM.

The database acts as the shared storage layer between the two main system components:

1. Django Web Application
2. Background Monitoring Worker

The Django application uses the database to store:

- User accounts
- Websites being monitored
- Website monitoring results

The monitoring worker reads websites from the database, performs health checks, and stores the results back as monitoring records.

Currently, PingRadar uses:

```
SQLite
```

for development because it provides:

- Simple setup
- No additional infrastructure requirements
- Easy local development

Future production deployments can migrate to PostgreSQL.

---

# 🧩 Database Architecture

```mermaid
flowchart TD

A[Django Application]

B[Monitoring Worker]

C[(SQLite Database)]

D[User Table]

E[Website Table]

F[StatusCheck Table]


A --> C

B --> C

C --> D

C --> E

C --> F

D --> E

E --> F
```

The database is shared between the Django application and the monitoring worker.

---

# 🗄️ Entity Relationship Diagram

```mermaid
erDiagram

USER ||--o{ WEBSITE : owns

WEBSITE ||--o{ STATUSCHECK : contains
```

Relationship summary:

```
User

 |
 |
Many Websites

 |
 |
Many StatusChecks
```

---

# 👤 User Model

PingRadar uses Django's built-in `User` model.

The user model handles:

- Authentication
- Login credentials
- User identity
- Ownership relationships

The relationship is defined in the Website model:

```python
owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    related_name='websites'
)
```

---

## User → Website Relationship

One user can own multiple monitored websites.

Example:

```
User: Naman

        |
        |
        +---- github.com
        |
        +---- example.com
        |
        +---- mywebsite.com
```

Django reverse relationship:

Without `related_name`:

```python
user.website_set.all()
```

With current implementation:

```python
user.websites.all()
```

The custom `related_name` provides a cleaner reverse lookup.

---

# 🌐 Website Model

The `Website` model represents a website that the user wants to monitor.

Model:

```python
class Website(models.Model):
```

---

## Fields

| Field | Type | Description |
|---|---|---|
| owner | ForeignKey | User who owns the website |
| name | CharField | Display name of the website |
| url | URLField | Website address |
| created_at | DateTimeField | Time when website was added |
| is_paused | BooleanField | Controls whether monitoring is active |

---

# Field Details

## owner

```python
owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    related_name='websites'
)
```

Purpose:

Connects every website to its owner.

Example:

```
User
 |
 |
Website
```

`on_delete=models.CASCADE` means:

If a user is deleted:

```
User deleted

      ↓

Owned websites deleted
```

---

## name

```python
name = models.CharField(max_length=100)
```

Stores the display name of the website.

Example:

```
"Google"
"Portfolio Website"
```

---

## url

```python
url = models.URLField(max_length=200)
```

Stores the website URL.

Example:

```
https://example.com
```

---

## created_at

```python
created_at = models.DateTimeField(
    auto_now_add=True
)
```

Automatically stores when the website was created.

Example:

```
Website Added

      ↓

created_at = 2026-08-05 10:30
```

---

## is_paused

```python
is_paused = models.BooleanField(
    default=False
)
```

Controls monitoring status.

Values:

| Value | Meaning |
|-|-|
| False | Website monitoring active |
| True | Monitoring paused |

---

# 📊 StatusCheck Model

The `StatusCheck` model stores every monitoring result.

Each time the worker checks a website, a new StatusCheck record is created.

Model:

```python
class StatusCheck(models.Model):
```

---

# Fields

| Field | Type | Description |
|---|---|---|
| website | ForeignKey | Related monitored website |
| timestamp | DateTimeField | Time of health check |
| is_up | BooleanField | Website availability status |
| response_time_ms | IntegerField | Request response time |
| status_code | IntegerField | HTTP response code |

---

# Field Details

## website

```python
website = models.ForeignKey(
    Website,
    on_delete=models.CASCADE,
    related_name='checks'
)
```

Connects a monitoring result to a website.

Relationship:

```
Website

   |
   |
Many StatusChecks
```

Reverse lookup:

```python
website.checks.all()
```

---

## timestamp

```python
timestamp = models.DateTimeField(
    auto_now_add=True,
    db_index=True
)
```

Stores when the monitoring check happened.

Example:

```
2026-08-05 21:00:00
```

The field also has:

```python
db_index=True
```

because timestamp queries are common.

Examples:

- Latest checks
- Monitoring history
- Sorting results

---

## is_up

```python
is_up = models.BooleanField()
```

Stores whether the website responded successfully.

Values:

| Value | Meaning |
|-|-|
| True | Website available |
| False | Website unavailable |

---

## response_time_ms

```python
response_time_ms = models.IntegerField(
    null=True,
    blank=True
)
```

Stores request latency.

Example:

```
120 ms
```

It allows:

```
NULL
```

because failed requests may not have response times.

---

## status_code

```python
status_code = models.IntegerField(
    null=True,
    blank=True
)
```

Stores HTTP response code.

Examples:

| Code | Meaning |
|-|-|
| 200 | Successful response |
| 404 | Not Found |
| 500 | Server Error |

Failed requests may not have a status code.

---

# 🔗 Database Relationships

## User → Website

Relationship:

```
One User

   |

Many Websites
```

Example:

```python
user.websites.all()
```

---

## Website → StatusCheck

Relationship:

```
One Website

      |

Many StatusChecks
```

Example:

```python
website.checks.all()
```

---

Example data:

```
User
 |
 |
Website
 |
 |
 +---- StatusCheck
 |
 +---- StatusCheck
 |
 +---- StatusCheck
```

---

# 🔒 Database Constraints

PingRadar enforces data integrity through database-level CheckConstraints.

## Unique Constraint

```python
models.UniqueConstraint(
    fields=['owner', 'url'],
    name='unique_website_per_user'
)
```

Meaning:

A user cannot add the same URL twice.

Example:

Allowed:

```
User A

google.com
```

Not allowed:

```
User A

google.com
google.com
```

However:

```
User A

google.com


User B

google.com
```

is allowed.

## CheckConstraints

### Website Model: timer_range_constraint

```python
models.CheckConstraint(
    condition=models.Q(timer__gte=5, timer__lte=10800),
    name='timer_range_constraint'
)
```

Meaning:

The monitoring interval (`timer`) must be between 5 and 10,800 seconds (5 seconds to 3 hours).

### StatusCheck Model: response_time_non_negative

```python
models.CheckConstraint(
    condition=models.Q(response_time_ms__gte=0) | models.Q(response_time_ms__isnull=True),
    name='response_time_non_negative'
)
```

Meaning:

`response_time_ms` must be a non-negative integer or NULL.

### StatusCheck Model: status_code_valid_range

```python
models.CheckConstraint(
    condition=models.Q(status_code__gte=100, status_code__lte=599) | models.Q(status_code__isnull=True),
    name='status_code_valid_range'
)
```

Meaning:

`status_code` must be a valid HTTP status code (100-599) or NULL.

## Why Database-Level Constraints?

Database-level constraints supplement view-level validation by:

1. **Enforcing data integrity at the storage layer**: Valid data is guaranteed regardless of how it's written (views, management commands, direct queries).

2. **Preventing data corruption**: Application bugs or bypass attempts cannot violate business rules.

3. **Raising IntegrityError**: Django raises `IntegrityError` when constraints are violated, which can be caught and handled in application code.

4. **Acting as a safety net**: Ensures consistency across multiple code paths that may write to the database.

---

# ⚡ Database Indexing

PingRadar uses SQLite indexes to optimize common query patterns.

## Index Structures

### Website Model Indexes

| Physical Index Name | Structure | Purpose |
|---------------------|-----------|---------|
| `monitor_website_owner_id_f574542f` | `owner_id` | Filtering websites by owner |
| `sqlite_autoindex_monitor_website_1` | `(owner_id, url)` | Enforcing website uniqueness per user |

### StatusCheck Model Indexes

| Physical Index Name | Structure | Purpose |
|---------------------|-----------|---------|
| `monitor_sta_website_f7a5c1_idx` | `(website_id ASC, timestamp DESC)` | Per-website history and latest-check retrieval |
| `monitor_statuscheck_timestamp_37bdd8af` | `timestamp` | Global timestamp ordering |
| `monitor_statuscheck_website_id_cf50a259` | `website_id` | Foreign-key lookups and related queries |

## EXPLAIN QUERY PLAN Findings

Index usage was verified using SQLite's `EXPLAIN QUERY PLAN` on representative application queries:

- **Website owner filtering** (`Website.objects.filter(owner=user)`) uses `monitor_website_owner_id_f574542f`.
- **Dashboard aggregation** (count queries with foreign key lookups) uses `monitor_statuscheck_website_id_cf50a259`.
- **Per-website history retrieval** (`website.checks.all()`) uses `monitor_sta_website_f7a5c1_idx`.
- **Latest-check prefetch** (`Prefetch(..., queryset=StatusCheck.objects.order_by("-timestamp")[:1])`) uses `monitor_sta_website_f7a5c1_idx`.
- **Global timestamp ordering** uses `monitor_statuscheck_timestamp_37bdd8af`.

## Index Audit Summary

No indexes were added or removed during this audit. The existing indexes effectively support the application's primary query patterns.

---

# 🧮 Model Helper Methods

The Website model contains additional logic.

---

# uptime_percentage()

```python
website.uptime_percentage()
```

Calculates website availability percentage.

Formula:

```
Successful Checks
----------------- × 100
Total Checks
```

Example:

```
100 successful checks

        /

100 total checks


= 100% uptime
```

Returns:

```
float
```

or:

```
None
```

when no checks exist.

---

# latest_check()

```python
website.latest_check()
```

Returns the latest monitoring result.

Example:

```
Website

 |
 |
Latest StatusCheck
```

Uses the ordering defined in StatusCheck:

```python
ordering = ['-timestamp']
```

---

```python
{
    "labels": [],
    "response_times": []
}
```

Used by the dashboard visualization.

---

# 🧪 Example ORM Queries

## Get user's websites

```python
Website.objects.filter(
    owner=user
)
```

---

## Get monitoring history

```python
website.checks.all()
```

---

## Get latest check

```python
website.checks.first()
```

---

## Find active websites

```python
Website.objects.filter(
    is_paused=False
)
```

---

# ⚠️ Current Database Limitations

## SQLite Usage

SQLite is suitable for:

- Development
- Learning
- Small workloads

Limitations:

- Limited concurrent writes
- Less suitable for large monitoring systems

Future improvement:

```
SQLite → PostgreSQL
```

---

## Query Optimization

### Dashboard Optimization

The dashboard view uses Django ORM optimizations to eliminate N+1 query problems:

**Implementation:**

```python
# Aggregate counts in a single query
site_stats = base_websites.aggregate(
    total_sites=Count("id"),
    active_sites=Count("id", filter=Q(is_paused=False)),
    paused_sites=Count("id", filter=Q(is_paused=True)),
)

# Annotate counts and prefetch latest check in one batch
websites = (
    base_websites.annotate(
        total_checks=Count("checks"),
        up_checks=Count("checks", filter=Q(checks__is_up=True)),
    )
    .prefetch_related(
        Prefetch(
            "checks",
            queryset=StatusCheck.objects.order_by("-timestamp")[:1],
            to_attr="latest_checks",
        )
    )
)
```

**Techniques Applied:**

- `aggregate()` calculates total, active, and paused website counts without iterating.
- `annotate()` computes `total_checks` and `up_checks` attributes in a single database query.
- `Prefetch()` with `to_attr="latest_checks"` retrieves only the latest `StatusCheck` per website using a batched query.
- Templates reuse prefetched results (`site.latest_checks[0]`) instead of calling `latest_check()` which would trigger additional queries.

### Website Detail Optimization

The website detail view retrieves all monitoring history efficiently:

**Implementation:**

```python
website = get_object_or_404(
    Website.objects.filter(owner=request.user).annotate(
        total_checks=Count("checks"),
        up_checks=Count("checks", filter=Q(checks__is_up=True)),
    ),
    id=website_id,
)

# Fetch complete history in one query
all_checks = list(website.checks.all())

# Use same list for table (first 20) and chart (all)
recent_checks = all_checks[:20]
check_history = _build_check_history(all_checks)
```

**Key Optimization:**

- Annotated `total_checks` and `up_checks` attributes are reused in templates for uptime calculation.
- Complete status-check history is fetched once using `website.checks.all()` and materialized into a list.
- The latest 20 checks for the historical table are derived from the in-memory list.
- The same list powers the response-time chart visualization.

**Data Transformation:**

The `_build_check_history()` function transforms `StatusCheck` objects into serializable dictionaries for the chart. This is a Python-side operation that works on already-retrieved data—no additional database queries are performed.

**Distinction:**

- **Database retrieval**: Fetching objects from the database (e.g., `website.checks.all()`).
- **Python-side transformation**: Processing retrieved objects into alternative formats (e.g., `_build_check_history()` converts model instances to dictionaries).

### Remaining Optimization Opportunities

- Monitor query performance as monitoring history grows significantly.
- Consider pagination or time-range filtering for websites with thousands of checks.
- Evaluate caching strategies for frequently accessed statistics.

---

# 🚀 Future Database Improvements

Possible improvements:

## PostgreSQL Migration

Benefits:

- Better scalability
- Improved concurrency
- Advanced indexing

---

## Status History Optimization

For very large monitoring history:

Possible approaches:

- Table partitioning
- Data retention policies
- Archiving old records

---

## Caching

Frequently requested data could be cached:

Examples:

- Latest status
- Uptime percentage
- Dashboard statistics

Possible technologies:

- Redis
- Django cache framework

---

# 📚 Learning Notes

The database design of PingRadar helped explore:

- Django ORM relationships
- Foreign keys
- Reverse relationships
- Database constraints
- Indexing
- Query optimization

The current design focuses on understanding relational database fundamentals before introducing more advanced production systems.
