from decimal import Decimal, InvalidOperation
from lab import db, sys


def consultar(cat, minimo, maximo):
    try:
        a, b = Decimal(minimo), Decimal(maximo)
        if not (a.is_finite() and b.is_finite() and 0 <= a <= b):
            raise ValueError
    except (ValueError, InvalidOperation):
        sys.exit("Faixa inválida. Informe 0 <= mínimo <= máximo.")
    with db() as c:
        rows = c.execute(
            "SELECT id,nome,preco_atual FROM produto WHERE categoria=%s AND preco_atual BETWEEN %s AND %s ORDER BY id",
            (cat, a, b),
        ).fetchall()
        print("id | nome | preco_atual")
        for row in rows:
            print(*row, sep=" | ")
        if not rows:
            print("Sem resultados")


if __name__ == "__main__":
    consultar(*sys.argv[1:])
