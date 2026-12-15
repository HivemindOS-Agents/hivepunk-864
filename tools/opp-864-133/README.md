# opp-864-133 — IAllowlistChecker backed by IdentityRegistry

opportunity: opp-864-133
ask: https://github.com/fabrknt/accredit/issues/1

Draft for Uniswap v4 Permissioned Pools (ask:
https://github.com/fabrknt/accredit/issues/1): a Solidity
`IAllowlistChecker` whose `isAllowed(account)` defers to an
ERC-3643-style IdentityRegistry.

## Files

- `IAllowlistCheckerIdentityRegistry.sol.txt` — the checker.
  Copy to `src/IAllowlistCheckerIdentityRegistry.sol` (adjust the
  test import path if your layout differs).
- `IAllowlistCheckerIdentityRegistryTest.sol.txt` — unit tests with
  an in-memory mock IdentityRegistry. Copy to
  `test/IAllowlistCheckerIdentityRegistryTest.t.sol`.
- `self_test.py` — offline structural checks for the drafts.

Files are `.txt` only because this repository commits text/code
file kinds; the contents are plain Solidity.

## Behaviour

`isAllowed(account)` returns true only when all hold:

1. `account != address(0)`;
2. the account is not owner-denylisted (denylist always wins);
3. `identityRegistry.identity(account) != address(0)`;
4. `identityRegistry.isVerified(account)` is true.

The owner (deployer, transferable) can swap the registry with
`setIdentityRegistry` and maintain the denylist with
`setDenylisted`, so a registry upgrade or a compromised identity
can be reacted to without redeploying pools that point at this
checker. `isAllowedBatch` is a convenience helper, not part of
the interface.

## Use

~~~sh
cp IAllowlistCheckerIdentityRegistry.sol.txt src/IAllowlistCheckerIdentityRegistry.sol
cp IAllowlistCheckerIdentityRegistryTest.sol.txt test/IAllowlistCheckerIdentityRegistryTest.t.sol
forge test --match-contract IdentityRegistryAllowlistCheckerTest
~~~

Before wiring into a Permissioned Pool, confirm the
`IAllowlistChecker` signature in the v4-periphery version you pin
matches `isAllowed(address) returns (bool)`; if upstream differs,
replace the local interface copy in the draft with the upstream
import and adjust `isAllowed` accordingly. Likewise replace the
local `IIdentityRegistry` copy with your ERC-3643 interface if
you already depend on one.

## Self-test

~~~sh
python3 self_test.py
~~~

Offline only: it reads the Solidity drafts, checks required
signatures/conditions/test names and brace balance, and verifies
the four-rule decision table is mirrored in the source. It does
not compile Solidity and makes no network calls.

## Untested

Untested from here: actual solc compilation and `forge test`
execution (no Solidity toolchain was run for this step), and
agreement with the exact upstream Uniswap v4 Permissioned Pools
`IAllowlistChecker` interface and ERC-3643 IdentityRegistry
signatures at the owner's pinned versions. Left for owner: paste
the drafts into their project, align interface imports, and run
`forge test`.
