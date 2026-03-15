import sys
import getpass
import os
from datetime import datetime, date, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich import box
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import DIVISAO_OPTIONS, MAX_PERIOD_DAYS
from auth import login
from api import fetch_data
from exporter import export_to_excel

console = Console()


# ---------------------------------------------------------------------------
# Helpers de UI
# ---------------------------------------------------------------------------

def print_header():
    console.print(
        Panel.fit(
            "[bold cyan]Exportador de Histórico de Relatórios[/bold cyan]\n"
            "[dim]Logística na Web – API de Transportes[/dim]",
            border_style="cyan",
        )
    )


def print_step(step: str, text: str):
    console.print(f"\n[bold yellow][ {step} ][/bold yellow] {text}")


def print_success(text: str):
    console.print(f"[bold green]✔  {text}[/bold green]")


def print_error(text: str):
    console.print(f"[bold red]✘  {text}[/bold red]")


def print_info(text: str):
    console.print(f"[cyan]ℹ  {text}[/cyan]")


# ---------------------------------------------------------------------------
# Entrada de dados
# ---------------------------------------------------------------------------

def ask_credentials() -> tuple[str, str]:
    print_step("LOGIN", "Informe suas credenciais de acesso.")
    email = Prompt.ask("  [bold]E-mail[/bold]")
    password = getpass.getpass("  Senha: ")
    return email.strip(), password.strip()


def ask_dates() -> tuple[date, date]:
    print_step("PERÍODO", f"Informe o período desejado (máximo {MAX_PERIOD_DAYS} dias).")

    while True:
        raw_start = Prompt.ask("  [bold]Data de início[/bold] [dim](DD/MM/AAAA)[/dim]")
        raw_end = Prompt.ask("  [bold]Data de fim[/bold]   [dim](DD/MM/AAAA)[/dim]")

        try:
            start = datetime.strptime(raw_start.strip(), "%d/%m/%Y").date()
            end = datetime.strptime(raw_end.strip(), "%d/%m/%Y").date()
        except ValueError:
            print_error("Formato de data inválido. Use DD/MM/AAAA.")
            continue

        if end < start:
            print_error("A data de fim não pode ser anterior à data de início.")
            continue

        delta = (end - start).days + 1
        if delta > MAX_PERIOD_DAYS:
            print_error(f"O período máximo é de {MAX_PERIOD_DAYS} dias. Você selecionou {delta} dias.")
            continue

        print_info(f"Período selecionado: {start.strftime('%d/%m/%Y')} até {end.strftime('%d/%m/%Y')} ({delta} dias)")
        return start, end


def ask_divisao() -> str | None:
    print_step("DIVISÃO", "Selecione a divisão:")

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("Opção", style="bold cyan", width=6)
    table.add_column("Descrição", style="white")
    for key, value in DIVISAO_OPTIONS.items():
        table.add_row(key, value)
    console.print(table)

    while True:
        choice = Prompt.ask("  [bold]Opção[/bold]", default="1")
        if choice in DIVISAO_OPTIONS:
            divisao_label = DIVISAO_OPTIONS[choice]
            if choice == "1":
                print_info("Divisão selecionada: Todos")
                return None
            print_info(f"Divisão selecionada: {divisao_label}")
            return divisao_label
        print_error(f"Opção inválida. Escolha entre {list(DIVISAO_OPTIONS.keys())}.")


# ---------------------------------------------------------------------------
# Fluxo principal
# ---------------------------------------------------------------------------

def run():
    console.clear()
    print_header()

    # 1. Login
    token = None
    while token is None:
        try:
            email, password = ask_credentials()
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                transient=True,
                console=console,
            ) as progress:
                progress.add_task("Autenticando...", total=None)
                token = login(email, password)
            print_success("Login realizado com sucesso!")
        except PermissionError as exc:
            print_error(str(exc))
            retry = Prompt.ask("  Tentar novamente?", choices=["s", "n"], default="s")
            if retry.lower() == "n":
                console.print("\n[dim]Encerrando...[/dim]")
                sys.exit(0)
        except Exception as exc:
            print_error(f"Erro inesperado no login: {exc}")
            sys.exit(1)

    # 2. Datas
    start_date, end_date = ask_dates()

    # 3. Divisão
    divisao = ask_divisao()

    # 4. Busca de dados
    print_step("CONSULTA", "Buscando dados na API...")
    records = []
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            transient=True,
            console=console,
        ) as progress:
            progress.add_task("Consultando API...", total=None)
            records = fetch_data(token, start_date, end_date, divisao)

        if not records:
            print_info("Nenhum registro encontrado para o período e divisão selecionados.")
        else:
            print_success(f"{len(records)} registro(s) encontrado(s).")

    except PermissionError as exc:
        print_error(str(exc))
        sys.exit(1)
    except Exception as exc:
        print_error(f"Erro ao consultar a API: {exc}")
        sys.exit(1)

    # 5. Exportação Excel
    print_step("EXPORTAÇÃO", "Gerando arquivo Excel...")
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            transient=True,
            console=console,
        ) as progress:
            progress.add_task("Exportando...", total=None)
            filepath = export_to_excel(records, start_date, end_date, divisao)

        print_success(f"Arquivo exportado com sucesso!")
        console.print(f"\n  [bold]Caminho:[/bold] [underline cyan]{filepath}[/underline cyan]")

        # Abre a pasta do arquivo automaticamente no Windows
        try:
            os.startfile(os.path.dirname(filepath))
        except Exception:
            pass

    except Exception as exc:
        print_error(f"Erro ao exportar o arquivo: {exc}")
        sys.exit(1)

    # 6. Nova consulta?
    console.print()
    again = Prompt.ask("  Realizar nova consulta?", choices=["s", "n"], default="n")
    if again.lower() == "s":
        run()
    else:
        console.print("\n[dim]Encerrando. Até logo![/dim]\n")


if __name__ == "__main__":
    run()
