# ExceptionGroup: report several independent failures at once instead of stopping at the first one.
# Balance and Signature are the reasons (peers). TxnCancelled is not a third peer: it is the result,
# so it IS the group that carries the reasons.


class BalanceException(Exception):
    pass


class SignatureException(Exception):
    pass


class TxnCancelledException(ExceptionGroup):
    # Raised automatically when any check fails; .exceptions holds every reason.
    pass


class Bank:
    def __init__(self, balance: int, signature: str) -> None:
        self.balance = balance
        self.signature = signature

    def withdraw(self, amount: int, signature: str) -> None:
        # Run every check and collect the failures: the customer hears all the reasons in one go.
        errors: list[Exception] = []
        if amount > self.balance:
            errors.append(BalanceException(f"need {amount}, have {self.balance}"))
        if signature != self.signature:
            errors.append(SignatureException("signature does not match"))
        if errors:
            raise TxnCancelledException(f"withdraw {amount} cancelled", errors)
        self.balance -= amount


log: list[str] = []


def attempt(amount: int, signature: str) -> None:
    bank = Bank(balance=100, signature="mahesh")
    try:
        bank.withdraw(amount, signature)
        log.append(f"{amount}: ok, balance {bank.balance}")
    except* BalanceException as g:  # runs if a BalanceException is inside the group
        log.append(f"{amount}: balance -> {g.exceptions[0]}")
    except* SignatureException as g:  # also runs if a SignatureException is inside: both can run
        log.append(f"{amount}: signature -> {g.exceptions[0]}")


attempt(50, "mahesh")  # passes both checks
attempt(500, "mahesh")  # balance only
attempt(50, "forged")  # signature only
attempt(500, "forged")  # both: both except* blocks run

print("\n".join(log))
assert log == [
    "50: ok, balance 50",
    "500: balance -> need 500, have 100",
    "50: signature -> signature does not match",
    "500: balance -> need 500, have 100",
    "500: signature -> signature does not match",
]

# Catch the whole thing in one place with a plain except (no star): you get the group itself.
try:
    Bank(100, "mahesh").withdraw(500, "forged")
except TxnCancelledException as t:
    print(f"{t.message}: {[type(e).__name__ for e in t.exceptions]}")
    assert [type(e) for e in t.exceptions] == [BalanceException, SignatureException]

# Handle only one reason: the rest is re-raised automatically, still as a group.
try:
    try:
        Bank(100, "mahesh").withdraw(500, "forged")
    except* BalanceException:
        pass
except ExceptionGroup as rest:
    print(f"re-raised: {[type(e).__name__ for e in rest.exceptions]}")
    assert [type(e) for e in rest.exceptions] == [SignatureException]
