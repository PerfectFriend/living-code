# CryptoCloud Storage Layer — Encrypted Distributed Storage (2026-08-23)

## Overview
Implemented `internal/cryptocloud/storage.go` + `internal/api/cryptocloud.go` — a fully encrypted, chunked, replicated storage engine integrated with PXNode auth. Build passes ✅.

## Architecture

### Core Concepts
| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Chunk Size | 4 MB | Optimal for network transfer & memory |
| Replication Factor | 3 | Byzantine fault tolerance (2 failures) |
| Min Client Contribution | 16 GB | Ensures network capacity |
| Encryption | AES-256-GCM | Authenticated encryption |
| Key Derivation | Per-file random 256-bit | Forward secrecy |

### Data Structures
```go
// Chunk - atomic storage unit
type Chunk struct {
    ID        string
    Hash      string        // SHA-256 of plaintext
    Size      int64
    Index     int           // Position in file
    FileID    string
    Replicas  []Replica     // Where copies live
    CreatedAt time.Time
}

// Replica - chunk copy on a node
type Replica struct {
    NodeID    string
    ChunkID   string
    Path      string        // Local path (empty = remote)
    Status    string        // healthy/degraded/lost
    LastCheck time.Time
}

// FileMeta - file metadata
type FileMeta struct {
    ID             string
    Name           string
    Size           int64
    ChunkCount     int
    Chunks         []string      // Chunk IDs in order
    OwnerID        string
    EncryptionKey  string        // Hex-encoded 32 bytes
    CreatedAt      time.Time
    UpdatedAt      time.Time
    Version        int
}
```

### Storage Engine (`StorageEngine`)
```go
func NewStorageEngine(config *StorageConfig) *StorageEngine {
    // Creates directories: chunks/, files/, nodes/, keys/
    // Loads existing data from disk
    // Generates self NodeInfo with disk capacity
}

func (e *StorageEngine) StoreFile(reader io.Reader, fileName, ownerID string) (*FileMeta, error)
func (e *StorageEngine) ReadFile(fileID string, writer io.Writer) error
func (e *StorageEngine) DeleteFile(fileID, ownerID string) error
func (e *StorageEngine) ListFiles(ownerID string) []*FileMeta
func (e *StorageEngine) GetClusterStatus() map[string]any
```

## API Endpoints (`/api/cryptocloud/*`)

| Method | Endpoint | Auth | Purpose |
|--------|----------|------|---------|
| POST | `/upload` | Bearer | Upload file (multipart) |
| GET | `/download?file_id=` | Bearer | Download file |
| GET | `/files` | Bearer | List user's files |
| GET | `/files/{id}` | Bearer | Get file metadata |
| POST | `/delete?file_id=` | Bearer | Delete file |
| GET | `/status` | Bearer | Cluster status |
| GET | `/nodes` | Bearer | Node list |
| GET/POST/DELETE | `/keys` | Bearer | Key management |

## Integration in main.go
```go
// Initialize
cryptoConfig := cryptocloud.DefaultConfig()
cryptoConfig.DataDir = filepath.Join(*dataDir, "cryptocloud")
cryptoStorage := cryptocloud.NewStorageEngine(cryptoConfig)
cryptoStorage.Start()
defer cryptoStorage.Stop()

// Register API
cryptoAPI := api.NewCryptoCloudAPI(cryptoStorage, authService)
cryptoAPI.RegisterRoutes(mux)  // Uses mux.Handle with RequireAuth
```

## Background Loops
```go
// Heartbeat - 30s interval
func (e *StorageEngine) heartbeatLoop()

// Replication - 5s interval
func (e *StorageEngine) replicationLoop()

// Health Check - 1m interval
func (e *StorageEngine) healthCheckLoop()

// Node failure handling
func (e *StorageEngine) handleNodeFailure(node *NodeInfo)
```

## Security Properties
- ✅ Per-file encryption keys (no master key)
- ✅ Chunk-level integrity (SHA-256 verified on read)
- ✅ Authenticated encryption (AES-GCM detects tampering)
- ✅ Owner-only access (enforced by auth middleware)
- ✅ Replication self-healing (lost/degraded detection)

## Testing
```bash
# Build
go build -ldflags="-s -w" -o ~/bin/ParanoidX ./cmd/ParanoidX

# Upload test
curl -X POST http://localhost:8080/api/cryptocloud/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test.pdf"

# List files
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/cryptocloud/files

# Download
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/cryptocloud/download?file_id=..." \
  -o downloaded.pdf

# Cluster status
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/cryptocloud/status
```

## Files
- `internal/cryptocloud/storage.go` — Core storage engine
- `internal/api/cryptocloud.go` — REST API handlers
- `cmd/ParanoidX/main.go` — Integration point