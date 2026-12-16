"""Estado transitório por sessão; não deve ser compartilhado entre pessoas."""
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class EstadoPlanejador:
    combinacoes: dict[str, pd.DataFrame] = field(default_factory=dict)
    mostradas: dict[str, pd.DataFrame] = field(default_factory=dict)

    def limpar(self) -> None:
        self.combinacoes.clear()
        self.mostradas.clear()
