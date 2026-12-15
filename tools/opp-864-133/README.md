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
  an in-memory mock IdentityRegistry, an AttemptCaller helper
  that exercises onlyOwner guards from a genuine non-owner, and
  an AttemptDeployer helper that exercises the constructor's
  zero-address revert via try/catch.
  Copy to `test/IAllowlistCheckerIdentityRegistryTest.t.sol`.
- `self_test.py` — offline structural checks for the drafts,
  including an exhaustive 16-combination decision-table mirror.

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
the interface. Zero-address registry/account inputs to the
owner setters revert with `ZeroAddress()`; `isAllowed(0)` is
false rather than reverting, so pool hooks can treat it as denied.
Registry changes take effect immediately: removing an identity
or toggling the verified flag off denies a previously allowed
account on the next check, even if the other flag is unchanged.

Tests cover: deployer is initial owner, verified+identity allowed,
unverified denied, missing identity denied, zero address denied,
denylist override and clearing, registry swap, non-owner attempts
to swap registry / set denylist / transfer ownership (via
AttemptCaller), zero registry setter and zero-address constructor
reversion (via AttemptDeployer try/catch), zero denylist account
and zero ownership-transfer reversion, ownership transfer, batch
matching singles, empty batch, identity removed denying a
verified account, verified toggled off denying an identified
account, idempotent denylist set/clear, and a mixed batch with
zero address, duplicate allowed account, and denylisted account.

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
the full decision table (all combinations of zero/non-zero
account, denylisted, identity presence, verified flag) is mirrored
in the source. It does not compile Solidity and makes no network
calls.

## Untested

Untested from here: actual solc compilation and `forge test`
execution (no Solidity toolchain was run for this step), and
agreement with the exact upstream Uniswap v4 Permissioned Pools
`IAllowlistChecker` interface and ERC-3643 IdentityRegistry
signatures at the owner's pinned versions.
Left for owner: paste the drafts into their project, align
interface imports, and run `forge test`.
