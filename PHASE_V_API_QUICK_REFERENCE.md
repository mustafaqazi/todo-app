# Phase V API Quick Reference

## Authentication
All endpoints require JWT in Authorization header:
```
Authorization: Bearer <JWT_TOKEN>
```

## Recurring Tasks

### Create Recurring Task
```bash
POST /api/tasks/recurring
Content-Type: application/json

{
  "title": "Weekly team meeting",
  "description": "Team sync meeting",
  "due_at": "2026-02-09T10:00:00Z",
  "timezone": "America/New_York",
  "recurrence_pattern": "weekly",
  "recurrence_config": {
    "interval": 1,
    "days_of_week": [0, 2, 4]  // Monday, Wednesday, Friday
  },
  "recurrence_end_date": "2026-12-31"
}
```

**Response:** 201 Created
```json
{
  "id": 42,
  "user_id": "user-123",
  "title": "Weekly team meeting",
  "recurrence_pattern": "weekly",
  "recurrence_config": {...},
  "next_occurrence": "2026-02-09T10:00:00Z",
  "total_instances": 1,
  "created_at": "2026-02-06T12:00:00Z",
  "updated_at": "2026-02-06T12:00:00Z"
}
```

### List Recurring Task Instances
```bash
GET /api/tasks/recurring/{task_id}/instances
```

**Response:** 200 OK
```json
[
  {
    "id": 42,
    "title": "Weekly team meeting",
    "due_at": "2026-02-09T10:00:00Z",
    "completed": false,
    "occurrence_date": "2026-02-09"
  }
]
```

### Update Recurrence Rule
```bash
PATCH /api/tasks/recurring/{task_id}/recurrence
Content-Type: application/json

{
  "recurrence_pattern": "weekly",
  "recurrence_config": {
    "interval": 2,
    "days_of_week": [0, 3]
  }
}
```

**Response:** 200 OK
```json
{
  "task_id": 42,
  "affected_instances": 5,
  "message": "Recurrence rule updated successfully"
}
```

### Stop Recurrence
```bash
DELETE /api/tasks/recurring/{task_id}/recurrence
```

**Response:** 204 No Content

---

## Reminders

### Create Reminder
```bash
POST /api/tasks/{task_id}/reminders
Content-Type: application/json

{
  "type": "email",
  "notify_before_minutes": 30,
  "timezone": "America/New_York"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "user_id": "user-123",
  "task_id": 42,
  "type": "email",
  "notify_before_minutes": 30,
  "timezone": "America/New_York",
  "scheduled_for": "2026-02-09T09:30:00Z",
  "created_at": "2026-02-06T12:00:00Z",
  "updated_at": "2026-02-06T12:00:00Z"
}
```

### List Task Reminders
```bash
GET /api/tasks/{task_id}/reminders
```

**Response:** 200 OK
```json
[
  {
    "id": 1,
    "user_id": "user-123",
    "task_id": 42,
    "type": "email",
    "notify_before_minutes": 30,
    "timezone": "America/New_York",
    "scheduled_for": "2026-02-09T09:30:00Z",
    "created_at": "2026-02-06T12:00:00Z",
    "updated_at": "2026-02-06T12:00:00Z"
  }
]
```

### Update Reminder
```bash
PUT /api/reminders/{reminder_id}
Content-Type: application/json

{
  "type": "push",
  "notify_before_minutes": 15,
  "timezone": "UTC"
}
```

**Response:** 200 OK

### Delete Reminder
```bash
DELETE /api/reminders/{reminder_id}
```

**Response:** 204 No Content

---

## Tags

### Create Tag
```bash
POST /api/tags
Content-Type: application/json

{
  "name": "urgent",
  "color": "#FF5733"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "user_id": "user-123",
  "name": "urgent",
  "color": "#FF5733",
  "usage_count": 0,
  "created_at": "2026-02-06T12:00:00Z",
  "updated_at": "2026-02-06T12:00:00Z"
}
```

### List Tags
```bash
GET /api/tags
```

**Response:** 200 OK
```json
[
  {
    "id": 1,
    "user_id": "user-123",
    "name": "urgent",
    "color": "#FF5733",
    "usage_count": 5,
    "created_at": "2026-02-06T12:00:00Z",
    "updated_at": "2026-02-06T12:00:00Z"
  }
]
```

### Assign Tags to Task
```bash
POST /api/tasks/{task_id}/tags
Content-Type: application/json

{
  "tag_ids": [1, 3, 5]
}
```

**Response:** 200 OK
```json
{
  "task_id": 42,
  "tags": [
    {
      "id": 1,
      "user_id": "user-123",
      "name": "urgent",
      "color": "#FF5733",
      "created_at": "2026-02-06T12:00:00Z",
      "updated_at": "2026-02-06T12:00:00Z"
    }
  ],
  "assigned_count": 3
}
```

### Remove Tag from Task
```bash
DELETE /api/tasks/{task_id}/tags/{tag_id}
```

**Response:** 204 No Content

### Set Task Priority
```bash
PUT /api/tasks/{task_id}/priority
Content-Type: application/json

{
  "priority": 3
}
```

**Response:** 200 OK
```json
{
  "task_id": 42,
  "priority": 3,
  "updated_at": "2026-02-06T12:00:00Z"
}
```

---

## Advanced Search

### Search Tasks
```bash
GET /api/tasks/search?q=meeting&status_filter=pending&priority=3&sort=due_date&sort_order=asc&limit=20&offset=0
```

**Query Parameters:**
| Param | Type | Default | Range | Description |
|-------|------|---------|-------|-------------|
| q | string | null | max 500 chars | Search query (title + description) |
| status_filter | string | null | pending\|completed\|all | Filter by status |
| priority | integer | null | 1-4 | Filter by priority |
| sort | string | due_date | due_date\|priority\|created_at\|title | Sort field |
| sort_order | string | asc | asc\|desc | Sort direction |
| limit | integer | 20 | 1-100 | Results per page |
| offset | integer | 0 | >= 0 | Pagination offset |

**Response:** 200 OK
```json
{
  "tasks": [
    {
      "id": 42,
      "user_id": "user-123",
      "title": "Team meeting",
      "description": "Weekly sync",
      "completed": false,
      "priority": 3,
      "due_at": "2026-02-09T10:00:00Z",
      "tags": ["work", "meeting"],
      "created_at": "2026-02-06T12:00:00Z",
      "updated_at": "2026-02-06T12:00:00Z"
    }
  ],
  "total": 15,
  "limit": 20,
  "offset": 0,
  "has_more": false,
  "query_time_ms": 45.5
}
```

---

## Error Responses

### 401 Unauthorized
```json
{
  "detail": "Invalid or expired token"
}
```

### 403 Forbidden
```json
{
  "detail": "Task does not belong to user"
}
```

### 404 Not Found
```json
{
  "detail": "Task not found"
}
```

### 409 Conflict
```json
{
  "detail": "Tag 'urgent' already exists for this user"
}
```

### 422 Unprocessable Entity
```json
{
  "detail": "Invalid timezone: America/InvalidZone. Use valid pytz zone"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Recurrence Pattern Examples

### Daily
```json
{
  "recurrence_pattern": "daily",
  "recurrence_config": {
    "interval": 1
  }
}
```

### Weekly (Mon, Wed, Fri)
```json
{
  "recurrence_pattern": "weekly",
  "recurrence_config": {
    "interval": 1,
    "days_of_week": [0, 2, 4]
  }
}
```

### Monthly (5th of each month)
```json
{
  "recurrence_pattern": "monthly_date",
  "recurrence_config": {
    "day_of_month": 5,
    "interval": 1
  }
}
```

### Monthly (Last Friday)
```json
{
  "recurrence_pattern": "monthly_weekday",
  "recurrence_config": {
    "week_number": "last",
    "day_of_week": 4,  // Friday
    "interval": 1
  }
}
```

### Custom (RFC 5545)
```json
{
  "recurrence_pattern": "custom",
  "recurrence_config": {
    "rrule_string": "FREQ=WEEKLY;BYDAY=MO,WE,FR;UNTIL=20261231"
  }
}
```

---

## Common Timezones

- UTC
- America/New_York
- America/Chicago
- America/Denver
- America/Los_Angeles
- Europe/London
- Europe/Paris
- Europe/Berlin
- Asia/Tokyo
- Asia/Shanghai
- Australia/Sydney

Full list: [IANA Time Zone Database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)

---

## Reminder Types

- `email`: Email notification
- `push`: Push notification (mobile/web)
- `in_app`: In-app notification

---

## Priority Levels

| Level | Name | Value |
|-------|------|-------|
| Low | Low | 1 |
| Medium | Medium | 2 |
| High | High | 3 |
| Critical | Critical | 4 |
