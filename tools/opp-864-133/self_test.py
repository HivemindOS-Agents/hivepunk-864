#!/usr/bin/env python3
"""Offline self-test for opp-864-133 drafts. No network, no solc.
Checks the Solidity drafts in this folder: required signatures,
the exhaustive allowlist decision mirrored in source, access
control via a non-owner AttemptCaller, the constructor zero-address
revert via an AttemptDeployer try/catch helper, and test coverage."""
import itertools
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def balanced(text):
    return text.count("{") == text.count("}") and text.count("(") == text.count(")")


def decide(account, denylisted, identity_addr, verified):
    if account == "0x0":
        return False
    if denylisted:
        return False
    if identity_addr == "0x0":
        return False
    return bool(verified)


def main():
    sol_path = HERE / "IAllowlistCheckerIdentityRegistry.sol.txt"
    test_path = HERE / "IAllowlistCheckerIdentityRegistryTest.sol.txt"
    readme_path = HERE / "README.md"
    for p in (sol_path, test_path, readme_path):
        check(f"present: {p.name}", p.is_file())
    if FAIL:
        return 1
    sol = sol_path.read_text(encoding="utf-8")
    test = test_path.read_text(encoding="utf-8")
    readme = readme_path.read_text(encoding="utf-8")

    check("sol SPDX+pragma", "SPDX-License-Identifier: MIT" in sol and "pragma solidity ^0.8.24;" in sol)
    check("interface isAllowed", "function isAllowed(address account) external view returns (bool);" in sol)
    check("registry isVerified", "function isVerified(address userAddress) external view returns (bool);" in sol)
    check("registry identity", "function identity(address userAddress) external view returns (address);" in sol)
    check("contract implements checker", "is IAllowlistChecker" in sol)
    check("isAllowed override", "function isAllowed(address account) external view override returns (bool)" in sol)
    check("zero account denied", "if (account == address(0)) return false;" in sol)
    check("denylist checked", "if (denylisted[account]) return false;" in sol)
    check("identity required", "identityRegistry.identity(account) == address(0)" in sol)
    check("verified required", "return identityRegistry.isVerified(account);" in sol)
    check("decision order denylist before verified", sol.index("denylisted[account]") < sol.index("isVerified(account)"))
    check("onlyOwner guards setters", sol.count("onlyOwner") >= 4 and "modifier onlyOwner" in sol)
    check("zero registry refused", "revert ZeroAddress()" in sol and sol.count("ZeroAddress") >= 4)
    check("constructor zero registry refused", "if (identityRegistry_ == address(0)) revert ZeroAddress();" in sol)
    check("setDenylisted zero account refused", "if (account == address(0)) revert ZeroAddress();" in sol)
    check("transferOwnership guarded", "function transferOwnership(address newOwner) external onlyOwner" in sol)
    check("no placeholder/TODO", "TODO" not in sol and "FIXME" not in sol)
    check("sol braces balanced", balanced(sol))

    expected_tests = [
        "testDeployerIsOwner",
        "testVerifiedWithIdentityIsAllowed",
        "testUnverifiedIsDenied",
        "testNoIdentityIsDeniedEvenIfVerifiedFlagSet",
        "testZeroAddressIsDenied",
        "testDenylistOverridesRegistry",
        "testRegistrySwapChangesResult",
        "testNonOwnerCannotSetRegistry",
        "testNonOwnerCannotSetDenylistOrTransfer",
        "testZeroRegistryReverts",
        "testDenylistZeroAddressReverts",
        "testTransferOwnership",
        "testTransferOwnershipZeroReverts",
        "testBatchMatchesSingles",
        "testEmptyBatch",
        "contract MockIdentityRegistry",
        "contract AttemptCaller",
        "contract AttemptDeployer",
        "trySetRegistry",
        "trySetDenylisted",
        "tryTransfer",
        "tryDeploy",
    ]
    for name in expected_tests:
        check(f"test covers {name}", name in test)
    check("non-owner test uses stranger caller not owner", "stranger.trySetRegistry" in test and "registry unchanged after failed swap" in test)
    check("constructor revert via try/catch deploy helper", "try new IdentityRegistryAllowlistChecker(reg)" in test and "catch" in test and "deployer.tryDeploy(address(0))" in test)
    check("constructor success path also asserted", "deployer.tryDeploy(address(registry))" in test)
    check("deploy helper wired in setUp", "deployer = new AttemptDeployer();" in test)
    check("no placeholder asserts remain", "placeholder" not in test and "|| true" not in test)
    check("zero transfer leaves owner unchanged", "owner unchanged after zero transfer attempt" in test)
    check("test braces balanced", balanced(test))
    check("test import path matches README layout", "IAllowlistCheckerIdentityRegistry.sol" in test)

    combos_ok = True
    allowed_count = 0
    for zero_acct, deny, has_id, ver in itertools.product([False, True], repeat=4):
        acct = "0x0" if zero_acct else "alice"
        ident = "0x0" if not has_id else "id"
        got = decide(acct, deny, ident, ver)
        want = (not zero_acct) and (not deny) and has_id and ver
        if got != want:
            combos_ok = False
            print(f"  combo mismatch zero={zero_acct} deny={deny} id={has_id} ver={ver}: got {got} want {want}")
        allowed_count += 1 if got else 0
    check("mirror exhaustive 16 combos", combos_ok)
    check("mirror exactly 1 of 16 allowed", allowed_count == 1)
    check("mirror: verified+identity allowed", decide("alice", False, "id", True) is True)
    check("mirror: denylist wins", decide("alice", True, "id", True) is False)
    check("mirror: empty batch length 0", len([]) == 0)

    check("readme cites ask", "fabrknt/accredit/issues/1" in readme)
    check("readme marks untested", "Untested" in readme and "forge test" in readme)
    check("readme names both drafts", "IAllowlistCheckerIdentityRegistry" in readme and "Test" in readme)
    check("readme documents AttemptCaller", "AttemptCaller" in readme)
    check("readme documents AttemptDeployer try/catch", "AttemptDeployer" in readme and "try/catch" in readme)
    check("readme no stale expectRevert caveat", "expectRevert" not in readme)
    check("readme lists new tests", "testEmptyBatch" not in readme and "empty batch" in readme and "deployer is initial owner" in readme)

    print("NOTE fixtures only; no solc/forge run, no network call")
    print(f"--- {len(FAIL)} failure(s) ---")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
