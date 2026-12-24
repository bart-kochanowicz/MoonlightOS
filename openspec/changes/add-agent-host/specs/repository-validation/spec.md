# Spec Delta

## MODIFIED Requirements

### Requirement: No real addresses or secrets in the repository
The repository SHALL contain no real IP addresses, hostnames, users, keys or secrets. Examples SHALL
use the RFC 5737 ranges 192.0.2.0/24 and 198.51.100.0/24, and the real inventory SHALL stay
git-ignored. A firewall rule MAY name a reserved block (private, shared, link-local, multicast or reserved) as a
whole, with the block's own prefix length. `scripts/validate.sh` SHALL enforce the IPv4 part of this rule.
[LOCAL] (AC-REPO-2)

#### Scenario: Address check
- **WHEN** `scripts/validate.sh` runs and no tracked or new file has an IPv4 address outside 192.0.2.0/24, 198.51.100.0/24, 127.0.0.0/8 or 0.0.0.0, except whole reserved blocks
- **THEN** the address check passes

#### Scenario: Real address added
- **WHEN** a tracked or new file that is not git-ignored contains a private (RFC 1918) address
- **THEN** `scripts/validate.sh` reports that file and line and exits 1

#### Scenario: Subnet inside a private block
- **WHEN** a tracked file names a smaller network inside a private block, or a block's address without its prefix length
- **THEN** `scripts/validate.sh` reports that file and line and exits 1

#### Scenario: Real inventory
- **WHEN** the git-ignored `ansible/inventory/hosts.yml` contains the client's real address
- **THEN** the address check ignores it
