# Task API w/ SQL Support

A simple FastAPI CRUD API w/ SQL for managing tasks.

## Getting started

Install dependencies:

```bash
pip install "fastapi[standard]" sqlmodel
```

Start the server:

```bash
fastapi dev
```

The API runs at `http://localhost:8000`.

OpenAPI docs (Swagger UI) are at [http://localhost:8000/docs](http://localhost:8000/docs).

Below is its corresponding seed table:

| ID    | Title       | Done |
|-------|-------------|--------|
| 1 | `Eat breakfast` | false |
| 2 | `Feed dawgs`    | false |
| 3 | `Game all day`  | false |

## Endpoints

### `GET /health`

Health check endpoint.

**Response**

```json
{
  "status": "ok"
}
```

**Example**

```bash
curl http://localhost:8000/health
```

### `GET /tasks`

Returns all tasks. Optional query parameters filter the list (the part after `?` — filters, not addresses).

| Query | Example | Effect |
|-------|---------|--------|
| `done` | `?done=true` | Only finished tasks |
| `done` | `?done=false` | Only open tasks |
| `search` | `?search=milk` | Title contains the word (case-insensitive) |

Filters can be combined: `?done=false&search=book`

**Response**

```json
[
  { "id": 1, "title": "Buy groceries", "done": false },
  { "id": 2, "title": "Walk the dog", "done": true },
  { "id": 3, "title": "Read a book", "done": false }
]
```

**Example**

```bash
curl "http://localhost:8000/tasks"
curl "http://localhost:8000/tasks?done=true"
curl "http://localhost:8000/tasks?search=milk"
```

### `GET /tasks/:id`

Returns a single task by id.

**Response (200)**

```json
{ "id": 1, "title": "Buy groceries", "done": false }
```

**Response (404)**

```json
{ "error": "Task 99 not found" }
```

**Example**

```bash
curl http://localhost:8000/tasks/1
curl http://localhost:8000/tasks/99
```

### `POST /tasks`

Creates a new task.

**Request body**

```json
{ "title": "Buy milk" }
```

**Response (201)**

```json
{ "id": 4, "title": "Buy milk", "done": false }
```

**Response (400)**

```json
{ "error": "title is required and cannot be empty" }
```

**Example**

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy milk"}'
```

### `PUT /tasks/:id`

Updates a task's `title` and/or `done`. Send one or both fields; omitted fields stay unchanged.

**Request body**

```json
{ "title": "Buy oat milk", "done": true }
```

**Response (200)**

```json
{ "id": 1, "title": "Buy oat milk", "done": true }
```

**Response (400)**

```json
{ "error": "request body must include title and/or done" }
```

**Response (404)**

```json
{ "error": "Task 99 not found" }
```

**Example**

```bash
curl -X PUT http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"done": true}'
```

### `DELETE /tasks/:id`

Deletes a task.

**Response (204)**

Empty body — success, nothing to return.

**Response (404)**

```json
{ "error": "Task 99 not found" }
```

**Example**

```bash
curl -X DELETE http://localhost:8000/tasks/1
```

### `GET /stats`

Returns computed counts for the current task list.

**Response**

```json
{ "total": 7, "done": 3, "open": 4 }
```

**Example**

```bash
curl http://localhost:8000/stats
```

### `POST /reset`

Restores the three seed example tasks. Useful for demos and testing.

**Response (200)**

```json
[
  { "id": 1, "title": "Eat breakfast", "done": false },
  { "id": 2, "title": "Feed dawgs", "done": true },
  { "id": 3, "title": "Game all day", "done": false }
]
```

**Example**

```bash
curl -X POST http://localhost:8000/reset
```


### SQL Query Observation

Everything is still saved since the `.db` file is persistent and the queries run in the `sqlite3` terminal are instant.