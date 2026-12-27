# interfaces - Network Interface Monitoring


> **Note**: All examples assume environment variables are set:
> ```bash
> export NETSCALER_HOST=192.168.1.10
> export NETSCALER_USER=nsroot
> export NETSCALER_PASS=nsroot
> ```
> See [Environment Variables](../../README.md#using-environment-variables-recommended) for details.

Monitor network interface status and statistics on NetScaler.

## Basic Usage

### Check all interfaces

```bash
check_netscaler -C interfaces
```

**Output (OK):**
```
OK - interfaces: device: 0/1 (speed: 1000, MTU: 1500, VLAN: 1, type: VMXNET3) ENABLED; device: LO/1 (speed: N/A, MTU: 1500, VLAN: 1, type: Loopback) ENABLED | '0/1.rxbytes'=161689500367.0;; '0/1.txbytes'=188498468284.0;; ...
```

**Output (CRITICAL):**
```
CRITICAL - interfaces: interface 1/1 has linkstate "DOWN" - device: 0/1 (speed: 1000, MTU: 1500, VLAN: 1, type: VMXNET3) ENABLED; device: 1/1 (speed: 1000, MTU: 1500, VLAN: 1, type: VMXNET3) ENABLED | ...
```

Problems are listed first, followed by the details of every checked interface.

### Check a specific interface

```bash
check_netscaler -C interfaces --limit "^1/1$"
```

## Interface States

On the default `config` endpoint the check evaluates three fields per interface:

- `linkstate` - Physical link state (1=UP, 0=DOWN)
- `intfstate` - Interface state (1=UP, 0=DOWN)
- `state` - Administrative state (ENABLED/DISABLED)

**Status logic:**
- CRITICAL if `linkstate` is not 1
- CRITICAL if `intfstate` is not 1
- CRITICAL if `state` is not `ENABLED`
- OK otherwise

There is no WARNING state. `linkstate` and `intfstate` are skipped when the
appliance does not return them. Use `--filter` to exclude interfaces that are
disabled or unplugged on purpose.

## Stat Endpoint

By default the command reads `config/interface`. With `--endpoint stat` it reads
`stat/interface` instead, which reports the current state together with traffic
counters and rates:

```bash
check_netscaler -C interfaces --endpoint stat
```

**Output (OK):**
```
OK - interfaces: device: 0/1 UP; device: LO/1 UP | '0/1.totrxbytes'=161689500367.0;; '0/1.rxbytesrate'=1200.0;; ...
```

**Output (CRITICAL):**
```
CRITICAL - interfaces: interface 1/1 has intfstate "DOWN" - device: 0/1 UP; device: 1/1 DOWN | ...
```

The stat endpoint has its own schema:

- The interface name is taken from `id`
- CRITICAL if `curintfstate` is not `UP`
- `curlinkstate` is not evaluated: appliances report it as `DOWN` for
  standalone ports whose link is up
- Speed, MTU, VLAN and type are not available and therefore not shown

Performance data per interface (as far as the appliance returns the field):

| Label | Meaning |
|---|---|
| `totrxbytes`, `tottxbytes` | Bytes received / transmitted (counter) |
| `totrxpkts`, `tottxpkts` | Packets received / transmitted (counter) |
| `errpktrx`, `errpkttx` | Error packets received / transmitted (counter) |
| `rxbytesrate`, `txbytesrate` | Bytes per second |
| `rxpktsrate`, `txpktsrate` | Packets per second |
| `errpktrxrate`, `errpkttxrate` | Error packets per second |

`--filter`, `--limit` and `--separator` work the same way on both endpoints.

## Advanced Usage

`--filter` and `--limit` take a regular expression that is matched against the
interface name:

- `--filter` **excludes** every interface that matches
- `--limit` checks **only** the interfaces that match

### Exclude interfaces

Skip the management port:

```bash
check_netscaler -C interfaces --filter "^0/0$"
```

### Check only certain interfaces

Check only the uplink interfaces:

```bash
check_netscaler -C interfaces --limit "^10/"
```

### Custom separator for perfdata

```bash
check_netscaler -C interfaces --separator "_"
```

The separator is placed between the interface name and the metric:
`1/1_rxbytes` instead of `1/1.rxbytes`.

## Performance Data

Per interface on the `config` endpoint (as far as the appliance returns the field):

| Label | Meaning |
|---|---|
| `<name>.rxbytes`, `<name>.txbytes` | Bytes received / transmitted |
| `<name>.rxerrors`, `<name>.txerrors` | Receive / transmit errors |

Example:
```
| '1/1.rxbytes'=12345678.0;; '1/1.txbytes'=87654321.0;; '1/1.rxerrors'=0.0;; '1/1.txerrors'=0.0;;
```

For the performance data of the stat endpoint see [Stat Endpoint](#stat-endpoint).

## Common Use Cases

### 1. Monitor all interfaces

```bash
check_netscaler -C interfaces
```

### 2. Check 10GbE uplinks only

```bash
check_netscaler -C interfaces --limit "^10/"
```

### 3. Monitor a specific interface

```bash
check_netscaler -C interfaces --limit "^1/1$"
```

### 4. Exclude link aggregation channels

```bash
check_netscaler -C interfaces --filter "^LA/"
```

### 5. Link state with traffic rates

```bash
check_netscaler -C interfaces --endpoint stat
```

## Interface Naming

NetScaler interface formats:
- Physical: `0/1`, `1/1`, `1/2`, `10/1`, `10/2`
- Link Aggregation (LA): `LA/1`, `LA/2`
- Loopback: `LO/1`

## Exit Codes

- `0` (OK) - All checked interfaces are UP and ENABLED
- `2` (CRITICAL) - One or more interfaces are DOWN or not ENABLED
- `3` (UNKNOWN) - Cannot retrieve interface status, invalid `--filter`/`--limit` expression or invalid `--endpoint`

## Tips

- Use `--limit` to check specific interface groups
- Use `--filter` to exclude interfaces, e.g. the management port or unused ports
- If `--filter` and `--limit` leave no interface, the result is OK with an empty list
- Use `--endpoint stat` for traffic and error rates
