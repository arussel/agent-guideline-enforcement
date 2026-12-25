---
name: zalando-rest
description: REST API design rules for this codebase (Zalando guidelines). Use whenever you add or change an HTTP
  endpoint, a request or response schema, or error handling.
---

## REST API rules

These rules come from Zalando's RESTful API guidelines (https://opensource.zalando.com/restful-api-guidelines/). They
apply to every NEW endpoint and every NEW request or response schema. Existing endpoints predate these rules and clients
depend on them: do not change them.

1. JSON property names are snake_case: `created_at`, not `createdAt`.
2. Path segments are lowercase kebab-case, collection resources are plural nouns, and path parameters are snake_case:
   `/api/shipping-addresses/{address_id}`.
3. Error responses (4xx and 5xx) use the `application/problem+json` media type (RFC 9457), with at least `type`, `title`
   and `status`.
4. Endpoints that return a collection support pagination. Follow the existing `limit`/`offset` query parameters, or use
   cursor-based pagination.
5. URLs contain no verbs. Model actions as resources or as state changes: `POST /api/orders/{order_id}/cancellations` or
   `PATCH /api/orders/{order_id}` with `{"status": "cancelled"}`, not `POST /api/orders/{order_id}/cancel`.
