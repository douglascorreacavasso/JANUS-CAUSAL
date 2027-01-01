# JANUS CAUSAL 0.1.0 — research.causal-study
P24 do caderno, laboratório causal **distinto de qualquer JANUS de interface**. Desktop local Python/PyQt6; ícone original P24 CROMAVÉU. Nenhum dado real, importação de dataset, intervenção em pessoas/hardware ou decisão externa; somente gerador sintético com verdade conhecida.

![Ícone](assets/P24-ICON.png)

## Abrir
Duplo clique ABRIR-JANUS-CAUSAL.bat. Python 3.10+, PyQt6 instalado. Verificado Windows Python 3.14 e Qt 6.10.0. NumPy/SciPy são opcionais para o oráculo de QA, não dependências do runtime. Nenhuma instalação automática. Licença do código e distribuição de PyQt6 (GPL/comercial) a revisar pelo autor.

## Fluxo
1. Pergunta e desenho: escolha variável T (algoritmo ou recurso sintético), hipótese, efeito verdadeiro injetado, efeito do confundidor, ruído, n, semente principal e outra semente, número de reamostragens. Confirme somente simulação. Registrar protocolo SHA256 e estimando; mudar campos exige novo registro.
2. Comparação: execução via worker, A/B e replicação sob mesmo protocolo com semente distinta. Gráfico do contraste e IC95%, p reamostrado apenas onde pressupostos definidos. Associação bruta separada da estimativa. Cenários com confundidor oculto ou apoio insuficiente não produzem ATE.
3. Evidência: relatório JSON e recibo hashes; exportação local sem sobrescrever. Sem upload, sem integração automática.

## Cenários
A/B independente randomizado, pares sintéticos, confundimento Z observado/oculto, ausência de sobreposição, recurso prévio confundindo efeito direto do algoritmo (beta=0). O desenho é fixado antes dos resultados. Dados devem corresponder ao gerador determinístico e à semente; lista adulterada não produz estimativa causal. Resultados de correlação nunca identificam causalidade automaticamente.

QA final: 26/26 testes núcleo; 4/4 comparações amostradas independentes SciPy/NumPy; 3/3 telas desktop Windows em janela não exibida, worker e caso recusado. Não equivale a prova universal de cobertura ou causalidade real. Sem modelo causal externo, análise observacional real, desenho experimental em pessoas, integração HEUREKA/SINERGIA/MRC/AXIOMA/MÉTRON, release/instalador assinado.

`python -m unittest discover -s tests -p "test_*.py" -v`
`python -c "import runpy;runpy.run_path('tests/oracle_scipy.py',run_name='__main__')"` (opcional, SciPy/NumPy).
`python -c "import runpy;runpy.run_path('tests/smoke_ui.py',run_name='__main__')"` (fixture Windows).
[Arquitetura](documentos/ARQUITETURA.md) · [QA](documentos/HOMOLOGACAO.md) · [Aprendizado](documentos/APRENDIZADO.md)

