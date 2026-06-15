```
 __       __  ______  __    __  ______  _______   ________  _______   ______   ______  
/  \     /  |/      |/  \  /  |/      |/       \ /        |/       \ /      | /      \ 
$$  \   /$$ |$$$$$$/ $$  \ $$ |$$$$$$/ $$$$$$$  |$$$$$$$$/ $$$$$$$  |$$$$$$/ /$$$$$$  |
$$$  \ /$$$ |  $$ |  $$$  \$$ |  $$ |  $$ |__$$ |$$ |__    $$ |  $$ |  $$ |  $$ \__$$/ 
$$$$  /$$$$ |  $$ |  $$$$  $$ |  $$ |  $$    $$< $$    |   $$ |  $$ |  $$ |  $$      \ 
$$ $$ $$/$$ |  $$ |  $$ $$ $$ |  $$ |  $$$$$$$  |$$$$$/    $$ |  $$ |  $$ |   $$$$$$  |
$$ |$$$/ $$ | _$$ |_ $$ |$$$$ | _$$ |_ $$ |  $$ |$$ |_____ $$ |__$$ | _$$ |_ /  \__$$ |
$$ | $/  $$ |/ $$   |$$ | $$$ |/ $$   |$$ |  $$ |$$       |$$    $$/ / $$   |$$    $$/ 
$$/      $$/ $$$$$$/ $$/   $$/ $$$$$$/ $$/   $$/ $$$$$$$$/ $$$$$$$/  $$$$$$/  $$$$$$/  
                                                                                                                                                               
  A Lightweight In-Memory Database Server (Built With Zero Cap Energy 🚀)
```

---

##  What's This Project Even About?

**MiniRedis** is a lightweight, in-memory key-value database server that's lowkey just Redis's cooler younger sibling. Built from scratch in Python using gevent, it's giving **minimalist energy** while handling multiple clients simultaneously. No cap. 💯

### Why You Should Care:
-  **Lightning Fast** - Everything lives in RAM (goodbye disk bottlenecks, bestie)
-  **Simple Vibes** - Easy-to-understand codebase (perfect for learning socket programming)
-  **RESP Protocol** - Uses the same wire protocol as real Redis (career-coded™)
-  **Multi-Client Support** - Handles multiple connections at once (parallel energy)
-  **Well-Commented** - Literally explaining every line like a TikTok tutorial

---

##  Quick Start 

### Prerequisites:
- Python 3.7+
- gevent library
- A working brain (optional but recommended)

### Installation:
```bash
# Clone or navigate to the project
cd MiniRedis

# Create virtual environment (touch grass prevention unit)
python3 -m venv redis_venv
source redis_venv/bin/activate

# Install dependencies
pip install gevent

# You're all set! 
```

### Running the Server:
```bash
python redis.py
# Output: Starting Redis server on 127.0.0.1:31337...
```

### Testing with Client:
```bash
python3
>>> from redis import Client
>>> c = Client()
>>> c.set('mood', 'absolutely slaying')
1
>>> c.get('mood')
b'absolutely slaying'
>>> print("We're cooked! ✨")
```

---

##  Supported Commands 

### Single Key Operations:
```python
# SET - Store a value (cache it, bestie!)
c.set('user:1:name', 'Tvnisxq')
# Returns: 1 (success, no cap)

# GET - Retrieve a value (bring it back)
c.get('user:1:name')
# Returns: b'Tvnisxq'

# DELETE - Remove a key (oof the memories)
c.delete('user:1:name')
# Returns: 1 if exists, 0 if ghost

# EXISTS - Check if key is still alive
c.exists('user:1:name')
# Returns: 1 (it exists) or 0 (it's gone fr fr)

# APPEND - Add to existing value
c.set('message', 'Hello')
c.append('message', ' World')  # Now it's 'Hello World'
```

### Bulk Operations (Multi-tasking Energy):
```python
# MSET - Set multiple key-value pairs (speedrun mode)
c.mset('k1', 'v1', 'k2', 'v2', 'k3', 'v3')
# Returns: 3 (number of pairs set)

# MGET - Get multiple values at once (bulk download)
c.mget('k1', 'k2', 'k3')
# Returns: [b'v1', b'v2', b'v3']

# FLUSH - Nuke the entire database (factory reset)
c.flush()
# Returns: 6 (number of keys deleted)
```

### Counter Operations (Math but make it trendy):
```python
# INCR - Increment value by 1
c.set('views', 0)
c.incr('views')  # Now it's 1
c.incr('views')  # Now it's 2
# Returns: new value

# DECR - Decrement value by 1
c.decr('views')  # Back to 1
# Returns: new value
```

### Key Management (It's Giving Organization):
```python
# KEYS - Find all keys matching pattern
c.keys('*')        # Get ALL keys (no cap)
c.keys('user:*')   # Get keys starting with 'user:'
# Returns: list of matching keys

# TYPE - Check what type of data a key holds
c.set('name', 'John')
c.type('name')
# Returns: 'string'

# DBSIZE - How many keys we got fam?
c.dbsize()
# Returns: total number of keys
```

### TTL Operations (Delete It Later, Chill):
```python
# EXPIRE - Set auto-delete timer on a key
c.set('otp_token', '123456')
c.expire('otp_token', 300)  # Delete after 5 minutes
# Returns: 1 (set successfully)

# TTL - Check how many seconds left
c.ttl('otp_token')
# Returns: seconds remaining

# PERSIST - Remove the timer (make it permanent)
c.persist('otp_token')
# Returns: 1 if timer was removed
```

---

## Examples 

### Use Case 1: User Session Caching
```python
from redis import Client

client = Client()

# Store user session (no disk queries needed)
client.mset(
    'session:user:123:token', 'abc123xyz',
    'session:user:123:username', 'Tvnisxq',
    'session:user:123:role', 'admin'
)

# Check user role instantly
role = client.get('session:user:123:role')
print(f"User role: {role.decode()}")

# Expire session after 1 hour
client.expire('session:user:123:token', 3600)
```

### Use Case 2: Counter/Analytics
```python
# Track page views (it's giving engagement metrics)
client.set('page:home:views', 0)
client.incr('page:home:views')  # User 1 visited
client.incr('page:home:views')  # User 2 visited
client.incr('page:home:views')  # User 3 visited

views = client.get('page:home:views')
print(f"Total views: {views.decode()}")  # Output: Total views: 3
```

### Use Case 3: Shopping Cart
```python
# Store cart items (nested data types fr)
client.set('cart:user:456', {
    'items': ['laptop', 'mouse', 'keyboard'],
    'total': 1500,
    'currency': 'USD'
})

cart = client.get('cart:user:456')
print(f"Cart: {cart}")
```

---

##  Architecture 

```
┌─────────────────┐
│   Client Code   │
└────────┬────────┘
         │
    ┌────▼─────────────────┐
    │  Client Class         │
    │ (Connection Handler)  │
    └────┬─────────────────┘
         │ (TCP Socket)
         │
    ┌────▼─────────────────┐
    │  Server Class         │
    │ (Listens on 31337)    │
    └────┬─────────────────┘
         │
    ┌────▼──────────────────────┐
    │  ProtocolHandler          │
    │  (RESP encoding/decoding) │
    └────┬──────────────────────┘
         │
    ┌────▼──────────────┐
    │  Command Executor │
    │  (GET, SET, etc)  │
    └────┬──────────────┘
         │
    ┌────▼──────────────┐
    │  Data Store (Dict)│
    │  self._kv = {}    │
    └───────────────────┘
```

---

##  Project Structure 

```
MiniRedis/
├── redis.py              # Main server code (all-in-one vibes)
├── requirements.txt      # Dependencies (just gevent, bestie)
├── README.md            # You are here 👈
├── tests/               # Unit tests (coming soon era)
│   └── test_redis.py
└── redis_venv/          # Virtual environment (don't commit this)
```

---

##  Known Limitations 

- ❌ **No persistence** - Data vanishes when server stops (RIP)
- ❌ **Single process** - Can't run multiple instances
- ❌ **No authentication** - Anyone can access (trusted network only)
- ❌ **No disk backup** - It's all in RAM, no cap
- ❌ **No replication** - Solo cup energy only

These are next on the roadmap tho! 🚀

---

## Performance Benchmarks 

On a modern machine:
- **SET operation**: ~0.1ms ⚡
- **GET operation**: ~0.05ms 🚀
- **Concurrent clients**: Up to 64 (configurable)
- **Data throughput**: Limited by network speed

---

## Roadmap

- [ ] **Persistence** - RDB snapshot save/load
- [ ] **Pub/Sub** - Message broadcasting (glow up incoming)
- [ ] **Replication** - Master-slave sync
- [ ] **Cluster mode** - Distribute the load (co-op energy)
- [ ] **Admin commands** - INFO, CONFIG, MONITOR
- [ ] **Full test suite** - 90%+ coverage
- [ ] **Performance optimization** - Indexing, compression
- [ ] **Docker support** - Container deployment

---


## Shoutouts

- **Charles Leifer** - Original blog post inspiration
- **Redis** - The actual GOAT database
- **Gevent** - Making concurrency not suck
- **You** - For reading this absolute banger of a README

---

## 🎯 Quick Command Cheat Sheet

```python
from redis import Client
c = Client()

# The Essentials
c.set(key, value)           # Store
c.get(key)                  # Retrieve
c.delete(key)               # Remove
c.mget(*keys)               # Bulk get
c.mset(*key_val_pairs)      # Bulk set
c.flush()                   # NUKE IT
c.incr(key)                 # +1
c.decr(key)                 # -1
c.keys(pattern)             # Search
c.expire(key, seconds)      # Timer
c.ttl(key)                  # Check timer
c.dbsize()                  # Count keys
```

---

**v1.0.0** - Gen Z Certified ✨
