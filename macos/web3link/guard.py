"""Optional Web3 helpers: profile hash, signed session check, token gate.

The app runs without these packages. If `web3` or `eth-account` is missing,
WEB3_AVAILABLE is False and the checks return False.
"""

import hashlib
import json
import os

WEB3_AVAILABLE = False
try:
    from web3 import Web3
    from eth_account import Account
    from eth_account.messages import encode_defunct

    WEB3_AVAILABLE = True
except Exception:  # package not installed
    Web3 = None
    Account = None
    encode_defunct = None


ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    }
]


class Web3Guard:
    """Profile hash, wallet signature check and an optional token gate."""

    def __init__(self, profile=None, rpc_url=None, wallet=None):
        self.rpc_url = rpc_url or os.getenv("WEB3_RPC_URL", "")
        self.wallet = wallet or os.getenv("GESTURE_WALLET", "")
        self.profile_hash = self.compute_profile_hash(profile or {})
        self.session_verified = False
        self.verified_address = ""
        self.w3 = None
        if WEB3_AVAILABLE and self.rpc_url:
            try:
                self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            except Exception:
                self.w3 = None

    @staticmethod
    def compute_profile_hash(config_dict):
        """SHA-256 of the config, with sorted keys, so the same config gives the same hash."""
        raw = json.dumps(config_dict, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def verify_signed_session(self, message_text, signature_hex, expected_address=None):
        """Recover the signer of a plain-text message and compare the address."""
        if not WEB3_AVAILABLE:
            return False
        address = expected_address or self.wallet
        try:
            msg = encode_defunct(text=message_text)
            recovered = Account.recover_message(msg, signature=signature_hex)
            ok = bool(address) and recovered.lower() == address.lower()
            self.session_verified = ok
            self.verified_address = recovered if ok else ""
            return ok
        except Exception:
            self.session_verified = False
            self.verified_address = ""
            return False

    def check_token_gate(self, contract_address, min_balance=1, wallet=None):
        """True if the wallet holds at least min_balance tokens (ERC-20 or ERC-721)."""
        owner = wallet or self.wallet
        if not (self.w3 and owner and contract_address):
            return False
        try:
            if not self.w3.is_connected():
                return False
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=ERC20_ABI,
            )
            bal = contract.functions.balanceOf(Web3.to_checksum_address(owner)).call()
            return bal >= min_balance
        except Exception:
            return False

    def audit_line(self, action, when):
        """Short audit string: profile hash, action and time."""
        return f"{self.profile_hash[:12]} {when:.3f} {action}"
