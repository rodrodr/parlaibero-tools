# Fighting privileges: pension reform in Brazil

<!-- eyebrow: Study 4 · Interpretive frames -->

*[Versión en español](../es/marcos.md) · [Tutorial index](../TUTORIAL.en.md)*

Between December 2016 and November 2019, Brazil's Chamber of Deputies debated two pension reforms: PEC 287/2016
[a proposed constitutional amendment], which stalled in February 2018, and PEC 6/2019, which became Constitutional
Amendment 103/2019. The 2019 government defended it as a reform to 'fight privileges'; the opposition called it the
destruction of the Previdência [social security]. This study gathers those debates in a library, finds their themes
with a word network, follows a frame, maps the institutions that are named and asks who names whom. In the last step,
a namesake turns the conclusion around.

<!-- side -->

**The chain in this study**

1. `library_create`: the library of the two reforms
2. `query_sql`: the library, month by month
3. `cooccurrence_network`: the themes
4. `distinctive_words`: two reforms, two parties
5. `collocations` and `term_frequency`: 'privilégios' [privileges]
6. `kwic`: read the frame before counting it
7. `comention_network`: the institutions
8. `mention_network`: who names whom

## 1. The library of the two reforms

> **Ask:** "Create a library, *previdencia*, with the interventions in Brazil's Chamber that name *reforma da
> previdência*, *previdência social* or *aposentadoria* at least twice, from December 2016 to November 2019,
> without the chair."
>
> *The agent uses* `library_create` (`countries=["BR"]`,
> `terms="reforma da previdência+previdência social+aposentadoria*"`, `min_occurrences=2`,
> `date_from="2016-12-01"`, `date_to="2019-11-30"`, `exclude_chair=true`).

The library holds 3,048 interventions from 500 sittings, spoken by 463 speakers: 1.7 million words. Of these, 98.6%
are linked to a deputy; women deputies are 15.3% of the speakers whose sex is in the register, and long turns barely
count (0.8% of the words). A passage such as *reforma da previdência social*, which two of the variants find, counts
only once towards the two mentions. A library is also a table, and it can be queried with SQL.

> **Ask:** "How is the library spread month by month?"
>
> *The agent uses* `query_sql`, joining the library with the interventions:

```sql
SELECT strftime(i.date, '%Y-%m') AS month, count(*) AS interventions, count(DISTINCT i.id_session) AS sessions
FROM lib.library_items li
JOIN lib.libraries l ON l.id = li.library_id
JOIN interventions i ON i.country = li.country AND i.id_int = li.id_int
WHERE l.name = 'previdencia'
GROUP BY 1 ORDER BY 1
```

<!-- viz:mar_meses -->
<!-- table:mar_meses -->
| Year | Interventions | Busiest month (interventions) |
|---|---:|---|
| 2016 | 125 | 2016-12 (125) |
| 2017 | 1,245 | 2017-03 (280) |
| 2018 | 233 | 2018-02 (84) |
| 2019 | 1,445 | 2019-07 (375) |
<!-- /table -->

The two reforms are visible. The first fills 2017 (280 interventions in March, 210 in December) and fades out in
February 2018, when the federal intervention in Rio de Janeiro prevented votes on constitutional amendments. The second
takes up 2019 and peaks in July, the month of the first vote on the floor, with 375 interventions.

## 2. The themes: a word network

> **Ask:** "What themes were discussed in the library, and which parties use them most? Leave out personal names."
>
> *The agent uses* `cooccurrence_network` (`library="previdencia"`, `layout="clusters"`, `exclude=[…]`,
> `output_dir=…`). It writes an interactive page, tables and a summary.

<!-- embed:redes/palavras.html 760 -->

<!-- table:mar_temas -->
| Theme | Most characteristic terms | Interventions with the theme (%) | Parties that use it most | Those that use it least |
|---:|---|---:|---|---|
| 1 | fásica, prestação continuada, previdenciários, regime geral da previdência, previdenciário, seguridade, déficit, funrural | 57.4 | PTB, PRB, DEM | PODE, PMDB, PSDB |
| 2 | regime próprio, sobre a reforma, votar a reforma, regime geral, contra a reforma, previdenciária, fiscal, regime | 54.8 | PSD, PODE, DEM | PT, PSL, PRB |
| 3 | nova previdência, previdência vai, brasil, aí, vai, dinheiro, mentira, economia | 98.0 | PSD, NOVO, PT | PMDB, PRB, PSDB |
| 4 | intermitente, tempo mínimo, tempo de contribuição, anos de contribuição, idade mínima, idade, homens, tempo mínimo de contribuição | 81.9 | PDT, PSB, PT | PMDB, NOVO, PSL |
| 5 | vivenciando, trabalhista, golpe, ilegítimo, governo ilegítimo, rentismo, reforma trabalhista, direitos | 79.7 | PT, PCDOB, PSOL | NOVO, PSDB, MDB |
| 6 | destruir a previdência, destruição da previdência social, destruição da previdência, chile, previdência privada, regime de capitalização, sistema de capitalização, capitalização | 44.9 | PDT, PTB, PT | PSDB, PSL, MDB |
| 7 | lucros e dividendos, combater privilégios, salários mínimos, antirreforma, abono salarial, ganha, viúva, salário mínimo | 64.7 | PDT, PSOL, PSB | PSDB, PR, PODE |
| 8 | prestação, continuada, bpc, benefício, benefício de prestação continuada, aposentadoria rural, financeiro, idosos | 24.4 | PTB, PRB, PSD | PODE, PSL, NOVO |
<!-- /table -->

The network has 245 terms and 1,649 links, grouped into eight themes. Each one is a vocabulary: one for the accounts
(*déficit*, *seguridade* [social security], *funrural*, theme 1), one for the rules (*tempo de contribuição*, *idade
mínima* [minimum age], theme 4) and one for the poorest (*benefício de prestação continuada*, *aposentadoria rural*,
theme 8). Three are competing frames. Theme 5, *golpe* [coup], *governo ilegítimo* [illegitimate government], *reforma
trabalhista* [labour reform], is the opposition's theme of 2016 and 2017: the PT, the PCdoB and the PSOL use it most.
Theme 6 joins *destruição da previdência* [destruction of the Previdência] with the Chilean model (*capitalização*,
*Chile*, *previdência privada* [private pensions]): in this library, denouncing the destruction of the system and
capitalisation are said together. Theme 7 brings together *combater privilégios* [fight privileges] with *lucros e
dividendos* [profits and dividends], *abono salarial* [wage bonus] and *salário mínimo* [minimum wage]: the
government's frame and the answer of those who ask who pays.

> [!NOTE]
> Personal names are taken out of the network with `exclude`, after a first reading of the themes: that is how the tool
> is meant to be used, proposing first and refining afterwards. The interventions column does not add up to 100: a
> theme is present in an intervention if one of its terms appears, and the themes overlap.

## 3. Two reforms, two parties

> **Ask:** "Which words set the debates of 2016 and 2017 apart from those of 2019?"
>
> *The agent uses* `distinctive_words` (`field="period"`, `a="2016-2017"`, `b="2019-2019"`,
> `library="previdencia"`, `exclude_chair=true`).

<!-- viz:mar_periodo -->
<!-- table:mar_periodo -->
|  | 2016–2017 | z | 2019 | z |
|---:|---|---:|---|---:|
| 1 | trabalhista | 13.8 | reais | 18.6 |
| 2 | golpe | 13.6 | sra | 17.4 |
| 3 | direitos | 13.3 | pobres | 16.1 |
| 4 | mulheres | 12.5 | aqui | 15.7 |
| 5 | de | 11.6 | eu | 15.5 |
| 6 | em | 11.6 | nós | 13.9 |
| 7 | as | 11.5 | oposição | 13.7 |
| 8 | trabalho | 10.8 | deputado | 13.2 |
| 9 | terceirização | 10.4 | educação | 13.0 |
| 10 | empresas | 9.6 | mais | 12.6 |
| 11 | trabalhadores | 9.4 | economia | 12.4 |
| 12 | contra | 9.2 | ganha | 12.2 |
| 13 | art | 9.0 | capitalização | 12.2 |
| 14 | março | 8.8 | privilégios | 12.2 |
| 15 | ano | 8.8 | reforma | 11.8 |
<!-- /table -->

The first reform was debated alongside others: *trabalhista* and *terceirização* are the 2017 labour reform and
outsourcing law, and *golpe* the frame through which the opposition read the change of government of
2016. The 2019 reform talks about money (*reais*, *economia*, *ganha*), about *pobres* [the poor], *capitalização* and
*privilégios*.

> **Ask:** "In 2019, which words set the PT apart from the PSL?"
>
> *The agent uses* `distinctive_words` (`field="party"`, `a="PT"`, `b="PSL"`, `library="previdencia"`,
> `date_from="2019-01-01"`, `exclude_chair=true`).

<!-- viz:mar_pt_psl -->
<!-- table:mar_pt_psl -->
|  | PT | z | PSL | z |
|---:|---|---:|---|---:|
| 1 | trabalhadores | 9.1 | eu | 13.1 |
| 2 | proposta | 8.2 | todos | 10.1 |
| 3 | se | 7.2 | nova | 9.3 |
| 4 | trabalhador | 7.0 | esquerda | 9.0 |
| 5 | salário | 6.7 | muito | 8.6 |
| 6 | povo | 6.2 | tenho | 8.4 |
| 7 | dos | 6.2 | psl | 7.8 |
| 8 | direitos | 6.1 | nosso | 7.7 |
| 9 | mínimo | 5.9 | meu | 7.5 |
| 10 | aposentar | 5.9 | meus | 7.4 |
| 11 | direito | 5.8 | segurança | 7.3 |
| 12 | mulheres | 5.7 | me | 7.2 |
| 13 | pobres | 5.5 | bem | 7.2 |
| 14 | social | 5.4 | minha | 6.5 |
| 15 | portanto | 5.4 | corrupção | 6.5 |
<!-- /table -->

The PT talks about *trabalhadores* [workers], *salário mínimo*, *povo* [people], *direitos* [rights], *mulheres*
[women] and *pobres*. The PSL, the governing party in 2019, speaks in the first person (*eu*, *meu*, *minha*, *tenho*),
names its opponent (*esquerda* [the left]) and uses the official label, *nova* previdência [new Previdência], along
with *segurança* [security] and *corrupção*.

## 4. 'Privilégios': one frame, two uses

> **Ask:** "Which words go with *privilégio* in the speeches of the PT, the PSOL, the PSL and Novo?"
>
> *The agent uses* `collocations` (`pattern="privilégio*"`, `library="previdencia"`, `party=…`), one party at a time.

> **Ask:** "How many times does each party say *combater privilégios* (or *combater os privilégios*), per million
> words?"
>
> *The agent uses* `term_frequency` (`pattern="combater privilégios+combater os privilégios"`, `by="party"`,
> `library="previdencia"`).

<!-- table:mar_privilegios -->
| Party | Interventions with 'privilégio*' | Words around it | 'Combater (os) privilégios' | Per million |
|---|---:|---|---:|---:|
| PT | 161 | combater, combate, não, acabar, ataca, combatendo | 61 | 95.8 |
| PSOL | 33 | combater, combate, acabar, diz, dizem, atacar | 12 | 87.9 |
| PSL | 17 | quer, precisa, aposentadoria, quem, previdência, não | 0 | 0.0 |
| NOVO | 11 | verdade, combater, hoje, não | 3 | 100.0 |
<!-- /table -->

<!-- table:mar_frase -->
| Party | Uses | Interventions | The party's words in the library | Per million |
|---|---:|---:|---:|---:|
| PT | 61 | 36 | 636,757 | 95.8 |
| PSB | 15 | 13 | 106,527 | 140.8 |
| PSOL | 12 | 9 | 136,484 | 87.9 |
| PL | 6 | 2 | 14,115 | 425.1 |
| PCDOB | 5 | 2 | 115,070 | 43.5 |
| NOVO | 3 | 3 | 29,993 | 100.0 |
<!-- /table -->

*Combater* heads the words that accompany *privilégio* in the PT and the PSOL, and comes second in Novo. The PT says
*combater privilégios* 61 times, more than any other party, and the PSL not once. Per million words the PT (95.8) comes
below the PSB, Novo and the PL, which say it far fewer times in far less speech: with counts this small, a small
party's rate jumps with every use. From the numbers alone, it
would seem that the PT had adopted the government's frame. You have to read it.

> **Ask:** "Show me some PT sentences with *combater privilégios*, at random."
>
> *The agent uses* `kwic` (`pattern="combater privilégios"`, `library="previdencia"`, `party="PT"`, `n=6`,
> `width=90`).

<!-- table:mar_kwic -->
| Date | Party | Context |
|---|---|---|
| 2017-11-28 | PT | …. Então, vão diminuir o valor da aposentadoria do trabalhador mais pobre. Isso é **combater privilégios** ? Chega a ser um acinte dizer que isso é combater privilégios. Quem trabalha no … |
| 2017-11-28 | PT | … mais pobre. Isso é combater privilégios? Chega a ser um acinte dizer que isso é **combater privilégios** . Quem trabalha no fundo de uma mina de carvão, por exemplo, terá que trabalhar … |
| 2019-04-03 | PT | … contra a reforma da Previdência. Argumentam que esta reforma da Previdência vai **combater privilégios** , mas isso é mentira. Nós desafiamos quem diz isso a mostrar qual é o privilégio… |
| 2019-07-09 | PT | …eforma perversa. E eles se escondem na cortina de fumaça de que a reforma é para **combater privilégios** . Essa reforma não combate privilégios. Ela atinge a maioria do povo brasileiro,… |
| 2019-04-03 | PT | …m um País continental como o Brasil. É bom lembrar, inclusive, que o discurso de **combater privilégios** não tem a menor sustentação, porque, na verdade, eles estão destruindo o direito… |
| 2019-02-20 | PT | …io de uma das questões da antirreforma da Previdência, que eles dizem que é para **combater privilégios** . Eu quero aqui falar com os trabalhadores da construção civil, com os metalúrgi… |
| 2019-04-16 | PT | …xto. Quero dizer que, ao contrário do que o Governo diz, essa reforma não é para **combater privilégios** , porque de 1 trilhão de economia que está previsto, 85% serão pagos pelos traba… |
<!-- /table -->

These are six interventions drawn at random, and one says the phrase twice. In all seven lines, the PT quotes the
frame in order to deny it: 'Isso é combater privilégios?' [Is this fighting
privileges?], 'isso é mentira' [that is a lie], 'cortina de fumaça' [smokescreen], 'essa reforma não é para combater
privilégios' [this reform is not for fighting privileges]. The frame is the government's; the uses are the
opposition's challenge to it.

> [!IMPORTANT]
> A count does not tell adopting a frame from disputing it. Before saying that a group "uses" a frame, read a random
> sample with `kwic` (`order="random"`), and if you are going to count it, count the sentences that assert it and
> those that deny it separately.

## 5. The institutions named together

> **Ask:** "Which institutions are named together in the library, and which ones do the left or the right name most?
> Consider the INSS, Congress, the STF, the TCU, the Central Bank, the Finance or Economy Ministry, the trade union
> confederations, the banks, the Armed Forces and the courts."
>
> *The agent uses* `comention_network` (`library="previdencia"`, `entities=[…]` with one pattern per institution,
> `groups={"esquerda": [PT, PSOL, PCdoB, PDT, PSB, REDE], "direita": [PSL, PL, PR, PP, DEM, …]}`, `min_co=8`).

<!-- embed:redes/atores.html 720 -->

<!-- table:mar_actores -->
| Institution | Interventions | Left | Right | Rest | Bias |
|---|---:|---:|---:|---:|---:|
| Bancos | 399 | 331 | 24 | 44 | 0.55 |
| Congresso Nacional | 335 | 219 | 56 | 60 | -0.01 |
| INSS | 248 | 147 | 53 | 48 | -0.18 |
| Forças Armadas | 218 | 146 | 39 | 33 | -0.03 |
| Tribunais e Judiciário | 171 | 87 | 39 | 45 | -0.28 |
| STF | 155 | 103 | 33 | 19 | -0.12 |
| Centrais sindicais | 76 | 71 | 0 | 5 | 1.00 |
| Ministério da Fazenda / Economia | 60 | 34 | 15 | 11 | -0.27 |
| TCU | 33 | 18 | 7 | 8 | -0.21 |
| Banco Central | 32 | 18 | 6 | 8 | -0.14 |
<!-- /table -->

The left talks about the reform far more (2,045 interventions, against 516 from the right and 487 from the rest), so
the bias does not compare counts: it compares the share of each group's interventions that name the institution, and
it runs from −1 (only the right) to +1 (only the left). The banks are the most named institution (399 interventions)
and, among the much-named ones, the most left-leaning (0.55): they are the ones who would gain from capitalisation. The trade union
confederations are named only by the left (71 of 76, bias 1.00). Congress and the Armed Forces, whose own pension
scheme was discussed separately, come out balanced; the courts and the ministry lean slightly to the right.

## 6. Who names whom: the namesake

> **Ask:** "Which deputies do the left, the right and the rest name? Give me the matrix between groups and each
> group's E-I index."
>
> *The agent uses* `mention_network` (`library="previdencia"`, `groups=…`, `target_scope="speakers"`,
> `min_mentions=3`).

The result says that the left mostly names itself: 99 mentions from left deputies to left deputies, and an E-I index
of −0.33 (from −1, only their own, to +1, only the others). The most named deputy receives 100 mentions. But that
deputy's name matches the Economy Minister's, and the minister was not a deputy: the tool looks names up in the
register of deputies sitting on that day, and it credited the deputy with the minister's mentions.

> **Ask:** "Declare the Economy Minister as an external actor, with the ways they are named, and run the network again."
>
> *The agent uses* `mention_network` with `external_actors=[{"name": "Ministro da Economia", "role": "ministro",
> "aliases": […]}]` and `target_scope="both"`. External actors are looked up before deputies.

<!-- viz:mar_mencoes -->
<!-- table:mar_mencoes -->
| Names | Named | Minister not declared | Minister declared |
|---|---|---:|---:|
| right | right | 7 | 7 |
| right | left | 8 | 3 |
| right | minister | — | 8 |
| right | rest | 6 | 6 |
| left | right | 34 | 31 |
| left | left | 99 | 10 |
| left | minister | — | 131 |
| left | rest | 16 | 10 |
| rest | right | 14 | 11 |
| rest | minister | — | 8 |
| rest | rest | 19 | 16 |
| E-I | left | −0.33 | +0.61 |
| E-I | right | +0.33 | +0.12 |
| E-I | rest | −0.15 | −0.18 |
<!-- /table -->

The conclusion is reversed. Mentions from the left to the left fall from 99 to 10; those from the left to the minister
number 131, 6.4 per hundred interventions of the group. The left's E-I index goes from −0.33 to +0.61: it does not
talk about its own, it talks about the government.

> [!WARNING]
> `mention_network` finds deputies by their name in the register. A minister, a governor or a judge who shares a
> deputy's name is mistaken for that deputy. Before reading the network, look at the most named, read a few lines on
> each with `kwic` and declare those who are not deputies as `external_actors`. For publication, describe the actors
> by their office, as here.

## 7. What the study allows us to say

**What the data say.** The two reforms have different vocabularies: the one of 2016 and 2017 is debated alongside the
labour reform and the change of government; the one of 2019, with money, capitalisation and privileges. The frame of
'fighting privileges' appears mostly in the mouths of the opposition, which quotes it to deny it. The left names
mostly the banks and the trade union confederations, and on the floor it addresses the minister, not its own.

**What they do not say.** A word network proposes themes; it does not prove them: each theme has to be read in its
interventions (the interactive page links the first ones to read). An institution's bias says who names it, not in
what sense.

**The checks in this study.** Describe the library and its calendar before analysing it; remove personal names from
the themes; read a frame before counting it; compare each group's proportions, not counts; and review the most named
in a mention network before interpreting it.

> **Ask for it all at once:** "Study the frames of the pension reform debate in Brazil's Chamber, from December 2016 to
> November 2019: create a library, describe it and show how it is spread month by month; find its themes with a word
> network without personal names; compare 2016–2017 with 2019 and the PT with the PSL; follow the frame of *combater
> privilégios* by party and read a sample before counting it; look at which institutions the left and the right name,
> and who names whom. Review the most named in the mention network and declare those who are not deputies as external
> actors. Describe people by their office."
