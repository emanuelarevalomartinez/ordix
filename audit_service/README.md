
# Audit - Service


## GraphQL url

```text
http://HOST:PORT/graphql
```

## Example graphql use

### Events by Order

```graphql
query {
  eventsByOrder(orderId: "0e141f13-2f0a-44c3-b20b-27d159bdc4cd") {
    eventId
    eventType
    sku
    quantity
    occurredAt
    traceId
  }
}
```


### Events by Time range

```graphql
query {
  eventsByTimeRange(
    from: "2026-01-01T00:00:00Z",
    to: "2026-12-30T00:00:00Z"
  ) {
    eventId
    eventType
    orderId
    sku
    occurredAt
  }
}
```

