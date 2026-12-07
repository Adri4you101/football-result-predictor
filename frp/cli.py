import argparse


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="frp", description="Pronosticador de porras")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("actualizar", help="Descarga histórico, calendario y cuotas")
    sub.add_parser("predecir", help="Genera site/data/laliga.json")
    sub.add_parser("backtest", help="Evalúa el modelo y elige el peso modelo/mercado")
    return p


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    raise SystemExit(f"Comando '{args.comando}' aún no implementado")
