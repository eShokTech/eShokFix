from dataclasses import dataclass, field


@dataclass
class RepairPaymentLine:
    """Un renglón de pago capturado en POS Reparación.

    applied_amount está expresado en la moneda base del expediente.
    received_amount está expresado en la moneda del pago.
    """

    payment_method: str
    received_amount: float
    currency_code: str = "MXN"
    exchange_rate: float = 1.0
    reference: str = ""
    applied_amount: float = 0.0
    change_amount: float = 0.0


@dataclass
class RepairPOSDraft:
    """Estado temporal del cobro de una reparación.

    No representa todavía una operación financiera ni una garantía oficial.
    """

    service_order_id: int
    currency_code: str
    subtotal: float
    discount: float
    total: float
    advance_recognized: float
    balance_due: float
    payments: list[RepairPaymentLine] = field(default_factory=list)
    total_applied: float = 0.0
    total_received_base: float = 0.0
    total_change_base: float = 0.0
    print_ticket: bool = True
    piece_source: str = "NONE"
    inventory_item_id: int | None = None

    @property
    def is_fully_paid(self) -> bool:
        return self.total_applied + 0.005 >= self.balance_due
