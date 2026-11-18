"""Gerador de dados SIMULADOS da frota (não há dados reais de clientes).

Cria em data/raw/ os arquivos de entrada do pipeline, em formatos e
convenções diferentes de propósito (CSV, TXT com "|" e JSON), e injeta
inconsistências e ineficiências conhecidas. O "gabarito" do que foi
injetado fica em data/simulacao/gabarito_simulacao.json e serve para
validar se o pipeline detecta o que deveria.

Uso:  python src/generate_data.py
"""
import json

import numpy as np
import pandas as pd

import config as cfg

rng = np.random.default_rng(cfg.RANDOM_STATE)
MESES = pd.period_range("2026-05", "2026-10", freq="M")

# --------------------------------------------------------------------------
# Perfis de frota (parâmetros SIMULADOS, plausíveis para o Brasil)
# --------------------------------------------------------------------------
PERFIS = {
    "leve": dict(
        uso="urbana", combustivel="gasolina/flex", modelos=["Furgão compacto", "Van de entrega", "Utilitário leve"],
        kml=9.0, km_mes=3200, manut_km=0.12, pedagio_km=0.025, imposto_mes=180.0, multa_prob=0.20,
        tanque=(50, 65), preco=6.30, vel=(36, 14, 100), rpm=(2000, 450), rota_fator=(2.5, 3.0),
    ),
    "media": dict(
        uso="mista", combustivel="diesel", modelos=["VUC", "Caminhão 3/4", "Caminhão toco"],
        kml=5.5, km_mes=5200, manut_km=0.30, pedagio_km=0.11, imposto_mes=450.0, multa_prob=0.25,
        tanque=(150, 200), preco=6.10, vel=(60, 16, 110), rpm=(1700, 300), rota_fator=(2.0, 2.6),
    ),
    "pesada": dict(
        uso="rodoviaria", combustivel="diesel", modelos=["Cavalo mecânico 6x2", "Cavalo mecânico 4x2"],
        kml=2.6, km_mes=9500, manut_km=0.55, pedagio_km=0.42, imposto_mes=900.0, multa_prob=0.30,
        tanque=(500, 700), preco=6.10, vel=(72, 10, 105), rpm=(1500, 220), rota_fator=(1.7, 2.1),
    ),
}

# Ineficiências injetadas (índice do veículo dentro do perfil -> tipo)
INJETADAS = {
    "leve": {2: "conducao", 6: "manutencao"},
    "media": {1: "conducao", 4: "rota", 9: "moderada"},
    "pesada": {0: "conducao", 3: "manutencao", 5: "rota"},
}

MULTAS_VALORES = [130.16, 195.23, 293.47]
DESC_MANUT = ["Troca de óleo e filtros", "Pastilhas de freio", "Pneus", "Revisão preventiva",
              "Suspensão", "Sistema elétrico", "Embreagem", "Alinhamento e balanceamento"]
GABARITO = {"inconsistencias_injetadas": {}, "ineficiencias_injetadas": [], "meses_sem_abastecimento": []}


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def gerar_placas(n):
    letras = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    usadas, saida = set(), []
    while len(saida) < n:
        l3 = "".join(rng.choice(letras, 3))
        if rng.random() < 0.5:  # padrão Mercosul LLLDLDD
            p = f"{l3}{int(rng.integers(0, 10))}{rng.choice(letras)}{int(rng.integers(0, 100)):02d}"
        else:  # padrão antigo LLL-DDDD
            p = f"{l3}-{int(rng.integers(1000, 10000))}"
        if p not in usadas and not p.startswith("ZZZ"):
            usadas.add(p)
            saida.append(p)
    return saida


def variante_placa(placa):
    base = placa.replace("-", "")
    opcoes = [placa, placa.lower(), base, base.lower(), f" {placa} "]
    return opcoes[int(rng.choice(len(opcoes), p=[0.35, 0.15, 0.25, 0.15, 0.10]))]


def num_br(v, prefixo=False):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}" if prefixo else s


def data_aleatoria(periodo, n):
    dias = periodo.days_in_month
    return sorted(pd.Timestamp(year=periodo.year, month=periodo.month, day=int(d)) for d in rng.integers(1, dias + 1, n))


def escolher(pool, inicio, qtd):
    return pool[inicio:inicio + qtd], inicio + qtd


def registrar(arquivo, tipo, qtd):
    GABARITO["inconsistencias_injetadas"].setdefault(arquivo, {})[tipo] = int(qtd)


# --------------------------------------------------------------------------
# 1) Cadastro da frota
# --------------------------------------------------------------------------
def gerar_frota():
    placas = gerar_placas(30)
    linhas, latentes, n = [], {}, 0
    for porte, p in PERFIS.items():
        for idx in range(10):
            n += 1
            vid = f"VEI-{n:03d}"
            tipo_inef = INJETADAS[porte].get(idx, "nenhuma")
            cons = float(np.clip(rng.normal(1.0, 0.035), 0.93, 1.07))
            manut = float(rng.normal(1.0, 0.08))
            ped = float(rng.normal(1.0, 0.08))
            rpm_f = float(rng.normal(1.0, 0.03))
            temp_off = float(rng.normal(0, 1.5))
            if tipo_inef == "conducao":
                cons, manut, rpm_f = rng.uniform(1.22, 1.32), manut * 1.15, rng.uniform(1.13, 1.18)
            elif tipo_inef == "manutencao":
                cons, manut, temp_off = rng.uniform(1.10, 1.18), rng.uniform(1.7, 2.2), rng.uniform(8, 11)
            elif tipo_inef == "rota":
                cons, ped = rng.uniform(1.04, 1.08), rng.uniform(*p["rota_fator"])
            elif tipo_inef == "moderada":
                cons, manut = rng.uniform(1.10, 1.14), manut * 1.2
            tanque = int(rng.integers(p["tanque"][0], p["tanque"][1] + 1))
            linhas.append(dict(
                veiculo_id=vid, placa=placas[n - 1], modelo=p["modelos"][int(rng.integers(0, len(p["modelos"])))],
                porte=porte, perfil_uso=p["uso"], combustivel=p["combustivel"],
                ano_fabricacao=int(rng.integers(2016, 2025)), capacidade_tanque_l=tanque,
            ))
            latentes[vid] = dict(porte=porte, cons=float(cons), manut=float(manut), ped=float(ped), rpm_f=float(rpm_f),
                                 temp_off=float(temp_off), km_base=p["km_mes"] * float(rng.normal(1.0, 0.10)),
                                 tanque=tanque, inef=tipo_inef)
            if tipo_inef != "nenhuma":
                GABARITO["ineficiencias_injetadas"].append(dict(
                    veiculo_id=vid, porte=porte, tipo=tipo_inef,
                    fator_consumo=round(float(cons), 3), fator_manutencao=round(float(manut), 3),
                    fator_pedagio=round(float(ped), 3)))
    frota = pd.DataFrame(linhas)
    frota.to_csv(cfg.ARQ_FROTA, index=False)
    return frota, latentes


# --------------------------------------------------------------------------
# 2) Custos "limpos" (antes de injetar problemas)
# --------------------------------------------------------------------------
def gerar_custos(frota, latentes):
    comb, manut, outros = [], [], []
    km_mes_real = {}
    sem_abast = {("VEI-004", "2026-07"), ("VEI-022", "2026-09")}
    for _, v in frota.iterrows():
        lat, p = latentes[v.veiculo_id], PERFIS[v.porte]
        for mi, per in enumerate(MESES):
            km_mes = max(500.0, lat["km_base"] * rng.normal(1.0, 0.08))
            kml_mes = p["kml"] / lat["cons"] * rng.normal(1.0, 0.03)
            litros_tot = km_mes / kml_mes
            n_ab = max(2, int(round(litros_tot / (0.7 * lat["tanque"]))))
            pesos = rng.dirichlet(np.full(n_ab, 20.0))
            datas = data_aleatoria(per, n_ab)
            preco_base = p["preco"] * (1 + 0.004 * mi)
            km_real = 0.0
            for w, d in zip(pesos, datas):
                lit = round(float(litros_tot * w), 2)
                km_i = round(float(lit * kml_mes * rng.normal(1.0, 0.03)), 1)
                preco = preco_base * rng.normal(1.0, 0.03)
                km_real += km_i
                if (v.veiculo_id, str(per)) not in sem_abast:
                    comb.append(dict(veiculo_id=v.veiculo_id, dt=d, litros=lit, valor=round(lit * preco, 2), km=km_i))
            km_mes_real[(v.veiculo_id, str(per))] = km_real
            # manutenção: eventos que somam o total mensal
            tot_m = p["manut_km"] * km_real * lat["manut"] * float(rng.lognormal(0, 0.25))
            n_ev = int(rng.integers(1, 4))
            for w, d in zip(rng.dirichlet(np.ones(n_ev)), data_aleatoria(per, n_ev)):
                manut.append(dict(veiculo_id=v.veiculo_id, dt=d, desc=DESC_MANUT[int(rng.integers(0, len(DESC_MANUT)))],
                                  valor=round(float(tot_m * w), 2)))
            # pedágio: 4 lançamentos semanais
            tot_p = p["pedagio_km"] * km_real * lat["ped"] * float(rng.normal(1.0, 0.10))
            for w, dia in zip(rng.dirichlet(np.full(4, 30.0)), (6, 13, 20, 27)):
                outros.append(dict(veiculo_id=v.veiculo_id, dt=pd.Timestamp(per.year, per.month, dia),
                                   cat="pedagio", valor=round(float(tot_p * w), 2), detalhe="Passagens da semana"))
            # impostos: rateio mensal
            outros.append(dict(veiculo_id=v.veiculo_id, dt=pd.Timestamp(per.year, per.month, 10), cat="impostos",
                               valor=round(p["imposto_mes"] * float(rng.normal(1.0, 0.02)), 2), detalhe="Rateio IPVA/licenciamento"))
            if rng.random() < p["multa_prob"]:
                outros.append(dict(veiculo_id=v.veiculo_id, dt=data_aleatoria(per, 1)[0], cat="multas",
                                   valor=float(rng.choice(MULTAS_VALORES)), detalhe="Infração de trânsito"))
            if rng.random() < 0.30:
                outros.append(dict(veiculo_id=v.veiculo_id, dt=data_aleatoria(per, 1)[0], cat="outros",
                                   valor=round(float(rng.uniform(40, 300)), 2), detalhe="Despesa operacional diversa"))
    GABARITO["meses_sem_abastecimento"] = [dict(veiculo_id=a, mes=b) for a, b in sorted(sem_abast)]
    return pd.DataFrame(comb), pd.DataFrame(manut), pd.DataFrame(outros)


# --------------------------------------------------------------------------
# 3) Gravação com formatos diferentes + injeção de problemas
# --------------------------------------------------------------------------
def duplicar(df, idx):
    copias = df.loc[idx].copy()
    copias["_ord"] = copias["_ord"] + 0.5
    return pd.concat([df, copias]).sort_values("_ord", kind="stable").reset_index(drop=True)


def gravar_combustivel(comb, frota):
    nome = cfg.ARQ_COMBUSTIVEL.name
    df = comb.merge(frota[["veiculo_id", "placa"]], on="veiculo_id").sort_values(["dt", "veiculo_id"]).reset_index(drop=True)
    df["unidade"] = "L"
    df["volume"] = df["litros"]
    df["valor_total_rs"] = df["valor"]
    df["km_percorridos"] = df["km"]
    pool = list(rng.permutation(len(df)))
    i = 0
    neg, i = escolher(pool, i, 5); df.loc[neg, "valor_total_rs"] *= -1; registrar(nome, "valor_negativo", 5)
    vinc, i = escolher(pool, i, 4); df.loc[vinc, "volume"] *= 10; registrar(nome, "volume_incoerente_acima_do_tanque", 4)
    k0, i = escolher(pool, i, 3); df.loc[k0, "km_percorridos"] = 0.0; registrar(nome, "km_zero_consumo_implausivel", 3)
    pat, i = escolher(pool, i, 3); df.loc[pat, "valor_total_rs"] = (df.loc[pat, "valor_total_rs"] * 1.7).round(2); registrar(nome, "preco_litro_atipico_sinalizado", 3)
    ml, i = escolher(pool, i, 8)
    df.loc[ml, "volume"] = (df.loc[ml, "volume"] * 1000).round(0); df.loc[ml, "unidade"] = "ml"; registrar(nome, "unidade_ml_convertida", 8)
    pvaz, i = escolher(pool, i, 4); inex, i = escolher(pool, i, 5)
    vvaz, i = escolher(pool, i, 4); dinv, i = escolher(pool, i, 3)
    dfp, i = escolher(pool, i, 3); dup, i = escolher(pool, i, 6)

    df["placa_raw"] = [variante_placa(p) for p in df["placa"]]
    df["dt_raw"] = df["dt"].dt.strftime("%d/%m/%Y")
    df.loc[pvaz, "placa_raw"] = ""; registrar(nome, "placa_vazia", 4)
    falsas = ["ZZZ-9999", "QQQ0A00", "ABC-0000", "zzz9z99", "XXX-1234"]
    for j, ix in enumerate(inex):
        df.loc[ix, "placa_raw"] = falsas[j]
    registrar(nome, "veiculo_inexistente", 5)
    df["valor_raw"] = df["valor_total_rs"].map(lambda x: f"{x:.2f}")
    df.loc[vvaz, "valor_raw"] = ""; registrar(nome, "valor_vazio", 4)
    for ix, s in zip(dinv, ["31/02/2026", "31/06/2026", "29/02/2026"]):
        df.loc[ix, "dt_raw"] = s
    registrar(nome, "data_invalida", 3)
    for ix, s in zip(dfp, ["15/03/2025", "10/01/2027", "05/12/2026"]):
        df.loc[ix, "dt_raw"] = s
    registrar(nome, "data_fora_do_periodo", 3)
    df["vol_raw"] = df["volume"].map(lambda x: f"{x:.2f}" if x < 100000 else f"{x:.0f}")
    df.loc[ml, "vol_raw"] = df.loc[ml, "volume"].map(lambda x: f"{x:.0f}")
    df["km_raw"] = df["km_percorridos"].map(lambda x: f"{x:.1f}")
    df["_ord"] = np.arange(len(df), dtype=float)
    df = duplicar(df, dup); registrar(nome, "registro_duplicado", 6)
    saida = df[["placa_raw", "dt_raw", "vol_raw", "unidade", "valor_raw", "km_raw"]]
    saida.columns = ["placa", "dt_abastecimento", "volume", "unidade", "valor_total_rs", "km_percorridos"]
    saida.to_csv(cfg.ARQ_COMBUSTIVEL, index=False)
    return len(saida)


def gravar_manutencao(manut, frota):
    nome = cfg.ARQ_MANUTENCAO.name
    df = manut.merge(frota[["veiculo_id", "placa"]], on="veiculo_id").sort_values(["dt", "veiculo_id"]).reset_index(drop=True)
    pool = list(rng.permutation(len(df)))
    i = 0
    neg, i = escolher(pool, i, 3); df.loc[neg, "valor"] *= -1; registrar(nome, "valor_negativo", 3)
    pvaz, i = escolher(pool, i, 2); vvaz, i = escolher(pool, i, 3); inex, i = escolher(pool, i, 3)
    dinv, i = escolher(pool, i, 2); abs_, i = escolher(pool, i, 2); dup, i = escolher(pool, i, 4)
    df["placa_raw"] = [variante_placa(p) for p in df["placa"]]
    df.loc[pvaz, "placa_raw"] = ""; registrar(nome, "placa_vazia", 2)
    for j, ix in enumerate(inex):
        df.loc[ix, "placa_raw"] = ["ZZZ-9999", "XXX-1234", "QQQ0A00"][j]
    registrar(nome, "veiculo_inexistente", 3)
    df["dt_raw"] = df["dt"].dt.strftime("%d/%m/%Y")
    for ix, s in zip(dinv, ["30/02/2026", "31/04/2026"]):
        df.loc[ix, "dt_raw"] = s
    registrar(nome, "data_invalida", 2)
    df.loc[abs_, "valor"] = [185000.00, 98500.00]; registrar(nome, "valor_incoerente_acima_do_maximo", 2)
    df["valor_raw"] = [num_br(v, prefixo=bool(rng.random() < 0.3)) for v in df["valor"]]
    df.loc[vvaz, "valor_raw"] = ""; registrar(nome, "valor_vazio", 3)
    variantes = ["Manutenção", "MANUTENCAO", "manut.", "Manutencao"]
    df["tipo_raw"] = [variantes[int(rng.integers(0, 4))] for _ in range(len(df))]
    df["_ord"] = np.arange(len(df), dtype=float)
    df = duplicar(df, dup); registrar(nome, "registro_duplicado", 4)
    linhas = ["# fonte: oficina_parceira_simulada (dados FICTÍCIOS)",
              "# formato: campos separados por | ; datas dd/mm/aaaa ; valores com vírgula decimal",
              "placa|data|tipo|descricao|valor"]
    for _, r in df.iterrows():
        linhas.append(f"{r.placa_raw}|{r.dt_raw}|{r.tipo_raw}|{r.desc}|{r.valor_raw}")
    cfg.ARQ_MANUTENCAO.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return len(df)


def gravar_json(outros, frota):
    nome = cfg.ARQ_OUTROS_JSON.name
    df = outros.merge(frota[["veiculo_id", "placa"]], on="veiculo_id").sort_values(["dt", "veiculo_id"]).reset_index(drop=True)
    pool = list(rng.permutation(len(df)))
    i = 0
    neg, i = escolher(pool, i, 3); df.loc[neg, "valor"] *= -1; registrar(nome, "valor_negativo", 3)
    vvaz, i = escolher(pool, i, 3); pvaz, i = escolher(pool, i, 3); inex, i = escolher(pool, i, 3)
    dinv, i = escolher(pool, i, 2); dup, i = escolher(pool, i, 4); cdesc, i = escolher(pool, i, 3)
    # dois valores absurdos: uma multa e um pedágio
    multas_idx = [k for k in pool[i:] if df.loc[k, "cat"] == "multas"][:1]
    ped_idx = [k for k in pool[i:] if df.loc[k, "cat"] == "pedagio"][:1]
    df.loc[multas_idx, "valor"] = 29350.00
    df.loc[ped_idx, "valor"] = 12000.00
    registrar(nome, "valor_incoerente_acima_do_maximo", len(multas_idx) + len(ped_idx))
    variantes = {"pedagio": ["Pedágio", "pedagio", "PEDAGIO", "Pedagio"], "multas": ["Multa", "multas", "MULTAS"],
                 "impostos": ["Impostos", "IPVA", "Licenciamento", "imposto"],
                 "outros": ["Outros", "Lavagem", "Estacionamento", "Rastreador"]}
    registros = []
    for k, r in df.iterrows():
        v = variantes[r["cat"]]
        registros.append(dict(veiculo=variante_placa(r["placa"]), data=r["dt"].strftime("%Y-%m-%d"),
                              categoria=v[int(rng.integers(0, len(v)))], valor=float(r["valor"]), detalhe=r["detalhe"]))
    for ix in vvaz:
        registros[ix]["valor"] = None
    registrar(nome, "valor_nulo", 3)
    for ix in pvaz:
        registros[ix]["veiculo"] = None
    registrar(nome, "veiculo_vazio", 3)
    for j, ix in enumerate(inex):
        registros[ix]["veiculo"] = ["ZZZ-9999", "XXX-1234", "QQQ0A00"][j]
    registrar(nome, "veiculo_inexistente", 3)
    for ix, s in zip(dinv, ["2026-02-30", "2026-09-31"]):
        registros[ix]["data"] = s
    registrar(nome, "data_invalida", 2)
    for ix, s in zip(cdesc, ["XPTO", "Tarifa X", "Misc."]):
        registros[ix]["categoria"] = s
    registrar(nome, "categoria_desconhecida_sinalizada", 3)
    final = []
    for k, r in enumerate(registros):
        final.append(r)
        if k in set(dup):
            final.append(dict(r))
    registrar(nome, "registro_duplicado", 4)
    doc = dict(fonte="sistema_tag_pedagio_e_financeiro_simulado", descricao="Pedágio, multas, impostos e outros (dados FICTÍCIOS)",
               moeda="BRL", formato_data="aaaa-mm-dd", registros=final)
    cfg.ARQ_OUTROS_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(final)


# --------------------------------------------------------------------------
# 4) Telemetria simulada (mesmo formato de saída do ESP32)
# --------------------------------------------------------------------------
def alerta_texto(porte, vel, rpm, temp, comb):
    lim = cfg.LIMITES_TELEMETRIA[porte]
    a = []
    if temp > lim["temp_max"]: a.append("TEMP_ALTA")
    if rpm > lim["rpm_max"]: a.append("RPM_ALTO")
    if vel > lim["vel_max"]: a.append("VEL_ALTA")
    if comb < lim["comb_min"]: a.append("COMB_BAIXO")
    return "|".join(a) if a else "OK"


def gerar_telemetria(frota, latentes, n_por_mes=60):
    linhas = []
    for _, v in frota.iterrows():
        lat, p = latentes[v.veiculo_id], PERFIS[v.porte]
        for per in MESES:
            dias = per.days_in_month
            ts = sorted(pd.Timestamp(per.year, per.month, int(rng.integers(1, dias + 1)), int(rng.integers(5, 22)),
                                     int(rng.integers(0, 60)), int(rng.integers(0, 60))) for _ in range(n_por_mes))
            for t in ts:
                vel = float(np.clip(rng.normal(p["vel"][0], p["vel"][1]), 0, p["vel"][2]))
                rpm = float(max(600, rng.normal(p["rpm"][0], p["rpm"][1]) * lat["rpm_f"]))
                temp = float(rng.normal(90 + lat["temp_off"], 4))
                comb = float(np.clip(rng.normal(55, 22), 3, 100))
                vel, rpm, temp, comb = round(vel, 1), int(round(rpm)), round(temp, 1), round(comb, 1)
                linhas.append(dict(veiculo_id=v.veiculo_id, data_hora=t.strftime("%Y-%m-%d %H:%M:%S"), velocidade_kmh=vel,
                                   rpm=rpm, temp_motor_c=temp, nivel_combustivel_pct=comb,
                                   alerta=alerta_texto(v.porte, vel, rpm, temp, comb)))
    df = pd.DataFrame(linhas)
    nome = cfg.ARQ_TELEMETRIA.name
    pool = list(rng.permutation(len(df)))
    i = 0
    tf, i = escolher(pool, i, 10); df.loc[tf, "temp_motor_c"] = -999.0; registrar(nome, "sensor_temperatura_invalido_-999", 10)
    rn, i = escolher(pool, i, 8); df["rpm"] = df["rpm"].astype(float); df.loc[rn, "rpm"] = np.nan; registrar(nome, "rpm_vazio", 8)
    vi, i = escolher(pool, i, 5); df.loc[vi, "velocidade_kmh"] = 350.0; registrar(nome, "velocidade_incoerente_350", 5)
    ve, i = escolher(pool, i, 6); df.loc[ve, "veiculo_id"] = "VEI-999"; registrar(nome, "veiculo_inexistente", 6)
    du, i = escolher(pool, i, 12)
    df["_ord"] = np.arange(len(df), dtype=float)
    df = duplicar(df, du); registrar(nome, "registro_duplicado", 12)
    df = df.drop(columns="_ord")
    df["rpm"] = df["rpm"].map(lambda x: "" if pd.isna(x) else str(int(x)))
    df.to_csv(cfg.ARQ_TELEMETRIA, index=False)
    return len(df)


def main():
    for pasta in (cfg.DATA_RAW, cfg.DATA_SIMULACAO):
        pasta.mkdir(parents=True, exist_ok=True)
    frota, latentes = gerar_frota()
    comb, manut, outros = gerar_custos(frota, latentes)
    n1 = gravar_combustivel(comb, frota)
    n2 = gravar_manutencao(manut, frota)
    n3 = gravar_json(outros, frota)
    n4 = gerar_telemetria(frota, latentes)
    GABARITO["linhas_geradas"] = dict(frota=len(frota), combustivel=n1, manutencao=n2, json_outros=n3, telemetria=n4)
    cfg.ARQ_GABARITO.write_text(json.dumps(GABARITO, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Dados simulados gerados em", cfg.DATA_RAW)
    print(GABARITO["linhas_geradas"])


if __name__ == "__main__":
    main()
