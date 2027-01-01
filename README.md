# JANUS CAUSAL

**Projeto independente — candidato de desenvolvimento (P24). Não instalado, não homologado como produto final.**

## Escopo funcional e arquitetura

Natureza: Laboratório de causalidade.

Design e fluxo: Editor de pergunta, variáveis e cenários comparativos, experimentos, medições e evidências, visual de efeito/incerteza; correlação separada de causalidade.

Arquitetura de código e contratos: janus/{study,design,intervention_registry,confounders,estimator,report}; seeds/protocolo/versão e amostra/holdout. Somente dados e experiências seguras, autorizadas.

Motores, reuso e integrações: HEUREKA, ONÍRIA, MRC, ATLAS, MNEMOS; SINERGIA para interações e ACASO resultados secundários.

Etapas/dependências de execução futura: Estudo sintético com causa conhecida > variação isolada > contrafactual com hipóteses > replicação independente.

Testes e critério de aceite: Confundimento, efeito nulo, alteração de recursos versus algoritmo, reexecução determinística, intervalo/incerteza e não extrapolação.

Vistas propostas: P24-T01 Pergunta & desenho  |  P24-T02 Comparação de efeitos  |  P24-T03 Evidência & relatório  |  Índice

## Evidência anterior e limites

Inventário R3 v6, 31/12/2026: R2 46 unitarios (26+20),4 SciPy,3 telas,3 guardas UI; DAG/oracle/replay/OOD

Somente sintetico, confundidor oculto/no overlap sem estimativa; sem decisao real.

Arquivo ZIP candidato original verificado por SHA256; seleção não destrutiva de texto..

## Publicação e dependências

Esta seleção preserva apenas fontes textuais próprias revisadas, testes e fixtures sintéticas identificadas. Exclui executáveis, imagens, dados privados, capturas, provas locais, backups e fornecedores com aprovação pública pendente. Não equivale ao pacote executável completo; executar apenas em ambiente de desenvolvimento auditado. Nenhuma nova suíte foi executada nesta triagem.

- Laboratório causal distinto do JANUS de integração visual; nenhuma conclusão causal sobre dados reais.

## R3 — auditoria descritiva da replicação
O painel informa a diferença entre estimativas, sobreposição dos intervalos de confiança,
mesmo sinal e, no recibo, cobertura do efeito injetado. São comparações descritivas de
duas sementes distintas no mesmo protocolo sintético, não testes formais de concordância,
nem evidência externa. A comparação é HOLD sem estimativas/intervalos válidos, com
confundimento oculto, sem sobreposição, em degeneração, entre protocolos diferentes ou
sementes iguais. O recibo do estudo inclui o resultado comparativo e suas referências
aos recibos primário e de replicação; replay integral é a verificação forte.

Testes: `python -m unittest discover -s tests -q`. O oráculo SciPy requer a pasta
`provas` e PYTHONPATH=. O smoke Qt offscreen não utiliza dados reais.
