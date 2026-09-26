# Adding ShortState method to store.DB

When the build complains about `t.store.ShortState undefined` in the SDK transport layer, you need to add a `ShortState()` method to the `*store.DB` type.

## Example implementation

Add this method to `internal/store/db.go` (typically after the `Close` method):

```go
// ShortState returns a short string representing the store state for SDK health.
func (s *DB) ShortState() string {
	if s == nil {
		return "nil"
	}
	return "ok"
}
```

## Why this works
- The SDK's `TransportEngine.Health()` method calls `store.ShortState()` to get a lightweight status.
- Returning `"ok"` is sufficient for basic health checks; you can enhance it later to reflect actual store state (e.g., based on DB connectivity, journal size, etc.).
- The nil check prevents panics if the store isn't initialized yet.

## Verification
After adding the method, rebuild:
```bash
go build ./internal/store
```
Then rebuild the SDK and main node to confirm the error is resolved.