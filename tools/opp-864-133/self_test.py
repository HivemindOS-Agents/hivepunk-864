#!/usr/bin/env python3
"""Offline self-test for opp-864-133 drafts. No network, no solc.
Checks the Solidity drafts in this folder: required signatures,
the four-rule allowlist decision mirrored in source, access
control, test coverage names, and brace balance."""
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
    # Mirror of isAllowed() in the Solidity draft.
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
    check("onlyOwner guards setters", sol.count("onlyOwner") >= 3 and "modifier onlyOwner" in sol)
    check("zero registry refused", "revert ZeroAddress()" in sol)
    check("no placeholder/TODO", "TODO" not in sol and "FIXME" not in sol)
    check("sol braces balanced", balanced(sol))

    expected_tests = [
        "testVerifiedWithIdentityIsAllowed",
        "testUnverifiedIsDenied",
        "testNoIdentityIsDeniedEvenIfVerifiedFlagSet",
        "testZeroAddressIsDenied",
        "testDenylistOverridesRegistry",
        "testRegistrySwapChangesResult",
        "testBatchMatchesSingles",
        "contract MockIdentityRegistry",
    ]
    for name in expected_tests:
        check(f"test covers {name}", name in test)
    check("test braces balanced", balanced(test))
    check("test import path matches README layout", "IAllowlistCheckerIdentityRegistry.sol" in test)

    # Decision-table mirror must agree with the rules asserted above.
    check("mirror: verified+identity allowed", decide("alice", False, "id", True) is True)
    check("mirror: unverified denied", decide("bob", False, "id", False) is False)
    check("mirror: no identity denied", decide("carol", False, "0x0", True) is False)
    check("mirror: zero denied", decide("0x0", False, "id", True) is False)
    check("mirror: denylist wins", decide("alice", True, "id", True) is False)

    check("readme cites ask", "fabrknt/accredit/issues/1" in readme)
    check("readme marks untested", "Untested" in readme and "forge test" in readme)
    check("readme names both drafts", "IAllowlistCheckerIdentityRegistry" in readme and "Test" in readme)

    print("NOTE fixtures only; no solc/forge run, no network call")
    print(f"--- {len(FAIL)} failure(s) ---")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
