# 14 зертханалық жұмыс CI CD және Continuous Testing

Репозиторий үшін build, analysis, test, coverage және browser тексерулері бар workflow дайындалды. Сол quality commands жергілікті ортада да орындалады; before/after арқылы failed test-тің gate-ке әсері көрсетіледі.

## 1 Git репозиторий

ExampleQA бұрыннан Git репозиторийі. Зертханалар қолданыстағы тарихты сақтап толықтырылады; қайта init қажет емес. Қате код пен corrected код separate modules ретінде version control-ға кіреді.

## 2 Жобаны орналастыру

Базалық жоба [GitHub ExampleQA](https://github.com/Akira-vs96/ExampleQA) ішінде бұрыннан бар. Осы өзгерістер local working tree-де дайын. Workflow жаңа commit/push немесе manual dispatch кезінде remote runner-де орындалады; осы есеп local run-ды GitHub remote execution деп көрсетпейді.

## 3 Unit Test

[6 жұмыс](../lab6/tests/test_units.py) және басқа Python suites CI `npm run check` командасына кіреді. Test discovery root pyproject арқылы backend, sro7 және sro8-ді қамтиды.

## 4 Dependency файлдары

[requirements-dev.txt](../../requirements-dev.txt) runtime/static/coverage/load құралдарын, [package-lock.json](../../package-lock.json) Playwright dependency graph-ын бекітеді. Python 3.13 және Node 22 workflow-де таңдалған.

## 5 CI платформасы

GitHub Actions таңдалды: repository-ге тікелей қосылады, Ubuntu runner, artifact upload және Pages бар. Workflow permissions тек contents:read; deployment permissions бөлек Pages workflow-де.

## 6 Workflow

[labs.yml](../../.github/workflows/labs.yml) push, pull_request және workflow_dispatch trigger алады. Existing SRO workflows сақталған. Бір failed step кейінгі dependent check-терді өткізбейді; artifact upload `if: always()` арқылы failure кезінде де орындалады.

## 7 Build Stage

`npm run build` static portal мен 15 Markdown report-тан labs.json құрады. Missing report build failure береді. React/Vite dependencies қажет емес: frontend осы repository-де HTML/CSS/JS.

## 8 Test Stage

`pytest -q --cov=qa_shop --cov-branch --cov-fail-under=85 ...`. JUnit XML және coverage JSON/XML/HTML жазылады. Күтпеген failed/error test quality command exit code-ын nonzero етеді.

## 9 Static Analysis Stage

Ruff root quality code-ты тексереді; intentionally faulty before modules explicit excluded. Lab8 before/after бөлек Pylint, Ruff және Radon арқылы қаралады. Corrected analysis failure gate-ті тоқтатады.

## 10 Coverage

Minimum combined statement/branch coverage = 85%, source scope `qa_shop`. Coverage пайызын тексеру CLI exit code арқылы орындалады; тек report шығару жеткіліксіз. [15 жұмыстың coverage есебі](../lab15/results/coverage.json) нақты мәндерді сақтайды.

## 11 Pipeline іске қосу

Жергілікті equivalent pipeline: `npm run check`. Ал local failed→fixed demonstration: `npm run lab14`. Remote GitHub run жаңа commit push/dispatch-ты қажет етеді; осы тапсырмада remote release жарияланған жоқ.

## 12 Pipeline нәтижесі

Stage-level command, duration және exit code [checks.json](../lab15/results/checks.json) немесе [full-checks.json](../lab15/results/full-checks.json) ішінде. Тәуелсіз specialized tests үшін `npm run lab15` browser/load/ZAP та орындайды.

## 13 Әдейі тест қатесі

`QA_VARIANT=before` fixture faulty pricing-ті dedicated regression suite-ке береді. Expected remains 6000, 8000, 0, 10600 және forbidden transition. Бұл live corrected source-ты бүлдірмей нақты failing test жасайды.

## 14 Failed Pipeline

[results/before.xml](results/before.xml) және [before.txt](results/before.txt): 5 failed test, pytest exit 1. GitHub step дәл осындай exit code алса job failed болады. Бұл local test-stage demonstration, remote Actions run URL-і емес.

## 15 Қатені түзету

Default corrected `qa_shop.pricing` таңдалады; suite expected өзгермейді. Formula, boundary, delivery order және state validation дұрыс нұсқаға ауысады.

## 16 Қайта орындау

[results/after.xml](results/after.xml): 10 passed, exit 0. [comparison.json](results/comparison.json) before exit=1 және after exit=0 шарттарын тексеріп, demonstration_passed сақтайды.

## 17 Quality Gate

Build success; Ruff zero diagnostics; corrected pytest no failure/error; coverage≥85%; lab8 Pylint/Radon/tests gate PASS; browser checks PASS. External DummyJSON run негізгі offline CI-ге кірмейді, себебі third-party service behavior-іне тәуелді.

## 18 Test Artifact

Workflow JUnit, coverage, before/after, screenshots, browser report және dist artifact-тарын 14 күн сақтайды. Local file-дар `backend/lab*/results` ішінде. GitHub-тың стандартты job status/check notifications механизмі қолданылады; бөлек email/Slack жіберілмейді.

## 19 Continuous Testing схемасы

```mermaid
flowchart LR
  G[Git push немесе PR] --> I[Dependencies]
  I --> B[Build]
  B --> A[Static analysis]
  A --> T[Unit API regression]
  T --> C{Coverage >= 85%}
  C -->|Pass| U[Browser tests]
  U --> Q{Quality gate}
  Q -->|Pass| P[Pages artifact deployment]
  C -->|Fail| F[Failed check және artifact]
  Q -->|Fail| F
```

Pages deployment quality job нәтижесіне dependency ретінде [Pages workflow](../../.github/workflows/pages.yml) арқылы байланыстырылған. Production backend deployment бұл оқу жобасының scope-ына кірмейді.

## 20 CI CD есебі

Pipeline source, local successful quality run және intentional failed/fixed evidence дайын. GitHub remote execution пен local execution мәртебелері ажыратылған. Continuous testing әр өзгерісте source contract, regressions және coverage-ті бір командамен тексереді.

## Порталдағы код және нәтижелер

Зертхана порталындағы LAB 14 есебінде before/after pricing коды, regression test script, GitHub Actions workflow және dependency файлы ашылады. Before/after pytest журналы, JUnit XML, comparison JSON және pipeline log да көрсетіледі. Демонстрацияны `npm run lab14` командасымен қайта орындауға болады; before-дағы exit code 1 күтілетін failed gate, after-дағы exit code 0 — түзетілген тесттер өткенін білдіреді.

## Тесттер мен CI/CD кезеңдерін іске қосу командалары

Әр кезең мен тестті жергілікті ортада бөлек немесе толық pipeline түрінде іске қосу командалары:

| Кезең / Тест | Іске қосу командасы | Күтілетін нәтиже |
| --- | --- | --- |
| Тәуелділіктерді орнату (Python + Node) | `python -m pip install -r requirements-dev.txt && npm ci` | Барлық тест және анализ құралдары орнатылады (`exit 0`) |
| Build Stage | `npm run build` | `dist/` және `dist/labs.json` жиналады (`exit 0`) |
| Unit Test (Lab 6) | `npm run lab6` немесе `.venv/bin/python -m pytest -q backend/lab6` | Unit тесттер сәтті өтеді (`exit 0`) |
| Барлық Python тесттері | `npm test` немесе `.venv/bin/python -m pytest -q` | Барлық suite-тер өтеді (`exit 0`) |
| Static Analysis Stage (Ruff) | `.venv/bin/python -m ruff check --config pyproject.toml backend/qa_shop backend/app backend/lab3 backend/lab4 backend/lab5 backend/lab6 backend/lab7/capture_debug.py backend/lab10 backend/lab11 backend/lab12 backend/lab13 scripts conftest.py` | 0 ескерту/қате (`exit 0`) |
| Static Analysis (Pylint + Ruff + Radon, Lab 8) | `npm run lab8` | Lab 8 сапа қақпасы `PASS` (`exit 0`) |
| Test Stage + Coverage Quality Gate (≥ 85%) | `.venv/bin/python -m pytest -q --cov=qa_shop --cov-branch --cov-fail-under=85 --cov-report=term-missing --junitxml=backend/lab15/results/pytest.xml` | Тесттер өтеді, coverage ≥ 85%, JUnit XML сақталады (`exit 0`) |
| Әдейі тест қатесі (Failed Pipeline — `before`) | `QA_VARIANT=before .venv/bin/python -m pytest -q backend/lab13/tests --junitxml=backend/lab14/results/before.xml` | 5 тест құлайды (`exit 1` — күтілетін failed gate) |
| Түзетілгеннен кейінгі қайта іске қосу (`after`) | `QA_VARIANT=after .venv/bin/python -m pytest -q backend/lab13/tests --junitxml=backend/lab14/results/after.xml` | 10 тест өтеді (`exit 0`) |
| Failed → Fixed демонстрациясы (Lab 14) | `npm run lab14` | `before.xml` (`exit 1`), `after.xml` (`exit 0`), `comparison.json` жазылады |
| Browser Regression (Playwright UI) | `npm run lab10` | Барлық UI тесттер өтеді (`exit 0`) |
| Толық жергілікті CI/CD Pipeline | `npm run check` | Build, Analysis, Tests, Coverage ≥ 85%, Demo және Lab 8 толық орындалады (`exit 0`) |

## Қорытынды

Зертханалық жұмыс барысында ExampleQA жобасы үшін `Git → Build → Test → Analysis → Quality Gate → Deploy` логикасына сәйкес CI/CD pipeline іске асырылды және тексерілді:

```text
Git (push / PR) → Build (npm run build) → Test (pytest + coverage ≥ 85% + Playwright) → Analysis (Ruff / Pylint / Radon) → Quality Gate (барлық кезеңдер PASS) → Deploy (GitHub Pages + Test Artifacts)
```

- **Git:** код пен тесттер Git репозиторийінде сақталады; `push`, `pull_request` немесе `workflow_dispatch` оқиғасы pipeline-ды іске қосады.
- **Build:** `npm run build` портал мен 15 зертхананың `labs.json` деректерін құрастырады.
- **Test:** `pytest` (unit, API, regression) және Playwright browser тесттері орындалып, JUnit XML мен coverage (≥ 85%) есебі генерацияланады; `QA_VARIANT=before` арқылы сәтсіз pipeline (`exit 1`) пен түзетілгеннен кейінгі сәтті pipeline (`exit 0`) дәлелденді.
- **Analysis:** Ruff, Pylint және Radon арқылы статикалық талдау және код сапасы тексеріледі.
- **Quality Gate:** Build, Analysis, Test, Coverage ≥ 85% және Browser тексерулерінің барлығы сәтті өткенде ғана сапа қақпасы ашылады.
- **Deploy:** Quality Gate өткен соң тест артефактілері сақталып (`actions/upload-artifact@v4`, 14 күн), `pages.yml` арқылы статикалық портал жарияланады.

## Бақылау сұрақтары

1. **CI дегеніміз не?**
   Continuous Integration (Үздіксіз интеграция) — әзірлеушілердің код өзгерістерін ортақ репозиторийге жиі біріктіріп, әр өзгеріс кезінде автоматты түрде құрастыру (build) және тестілеуді іске қосатын тәжірибе.

2. **CD дегеніміз не?**
   Continuous Delivery / Continuous Deployment (Үздіксіз жеткізу / орналастыру) — барлық автоматты тексерулерден өткен кодты релизге дайындау (Delivery) немесе өндірістік ортаға автоматты түрде орналастыру (Deployment) процесі.

3. **CI/CD не үшін қажет?**
   Қателерді ерте анықтау, қолмен орындалатын қателіктерді азайту, релиз жылдамдығын арттыру және өнімнің тұрақты сапасын қамтамасыз ету үшін қажет.

4. **Continuous Testing дегеніміз не?**
   Continuous Testing — бағдарламалық жасақтаманы жеткізу конвейерінің әр кезеңінде автоматтандырылған тесттерді үздіксіз орындап, бизнес-тәуекелдер мен сапа туралы жедел кері байланыс алу тәсілі.

5. **Pipeline дегеніміз не?**
   Pipeline — бастапқы кодты жинау, тестілеу, талдау және орналастыруға дейінгі автоматтандырылған кезеңдердің реттелген тізбегі.

6. **Stage дегеніміз не?**
   Stage — pipeline ішіндегі белгілі бір мақсатқа арналған логикалық кезең (мысалы: Build, Test, Static Analysis, Deploy).

7. **GitHub Actions дегеніміз не?**
   GitHub Actions — GitHub репозиторийлеріне кіріктірілген CI/CD платформасы; YAML workflow файлдары арқылы оқиғаларға (push, pull_request және т.б.) жауап ретінде автоматты тапсырмаларды орындайды.

8. **GitLab CI дегеніміз не?**
   GitLab CI/CD — GitLab платформасына кіріктірілген автоматтандыру жүйесі; жобаның түбіріндегі `.gitlab-ci.yml` файлы арқылы pipeline кезеңдерін басқарады.

9. **Workflow дегеніміз не?**
   Workflow — GitHub Actions-тағы автоматтандырылған процесс сипаттамасы (`.github/workflows/*.yml`), онда триггерлер (on), жұмыстар (jobs) және қадамдар (steps) анықталады.

10. **Build Stage не үшін қажет?**
    Кодтың дұрыс компиляцияланатынын, тәуелділіктердің орнатылатынын және орындалатын/жарияланатын пакеттің (мысалы, `dist/`) қатесіз жиналатынын тексеру үшін қажет.

11. **Test Stage не үшін қажет?**
    Жүйенің функционалдық және регрессиялық талаптарға сәйкестігін автоматты тесттер (unit, API, UI) арқылы тексеріп, ақауларды релизге жібермеу үшін қажет.

12. **Quality Gate дегеніміз не?**
    Quality Gate — кодтың келесі кезеңге немесе релизге өтуіне қойылатын автоматты сапа критерийлерінің жиынтығы (мысалы: барлық тесттер өтуі, статикалық талдау қатесіз болуы, coverage ≥ 85%).

13. **Artifact дегеніміз не?**
    Artifact — pipeline орындалу нәтижесінде құрылған және кейін қарау немесе орналастыру үшін сақталатын файлдар (JUnit XML есептері, coverage есептері, скриншоттар, құрастырылған `dist/` пакеті).

14. **CI кезінде Unit Test неге орындалады?**
    Unit тесттер өте жылдам орындалады, жеке функциялар мен модульдердегі логикалық қателерді бірден анықтайды және күрделі интеграциялық кезеңдерге дейін жедел кері байланыс береді.

15. **Pipeline Failure дегеніміз не?**
    Pipeline Failure — конвейердегі кез келген қадамның нөлден өзгеше қайтару кодымен (exit code ≠ 0) аяқталуы (құрастыру қатесі, сәтсіз тест, линтер немесе coverage шегінен өтпеуі), соның салдарынан келесі кезеңдер мен деплой тоқтатылады.

16. **Continuous Integration артықшылығы қандай?**
    Интеграциялық қайшылықтарды азайтады, ақауларды ерте табады, код сапасын тұрақты деңгейде ұстайды, командалық жұмысты жеделдетеді және релиз тәуекелін төмендетеді.

17. **Automated Testing CI/CD-ге қалай енгізіледі?**
    Тест командалары (`pytest`, `playwright`, т.б.) workflow файлындағы Test Stage қадамдарына қосылады, нәтижелер JUnit/HTML артефакт ретінде сақталады, ал тест құлаған жағдайда exit code ≠ 0 арқылы pipeline тоқтатылады.

18. **Static Analysis pipeline-да не үшін орындалады?**
    Кодты іске қоспай-ақ синтаксистік қателерді, стиль бұзушылықтарын, қауіпсіздік осалдықтарын және артық күрделілікті ерте анықтау үшін орындалады (Ruff, Pylint, Radon).

19. **Test Coverage Quality Gate ретінде қолданылуы мүмкін бе?**
    Иә, қолданылады. Мысалы, `--cov-fail-under=85` параметрі арқылы кодтың қамтылуы белгіленген шектен (85%) төмен болса, pipeline автоматты түрде сәтсіз аяқталып, Quality Gate-тен өтпейді.

20. **Continuous Testing пен дәстүрлі Testing айырмашылығы қандай?**
    Дәстүрлі тестілеу әдетте әзірлеу аяқталғаннан кейін кеш кезеңде және көбіне қолмен жүргізіледі, ал Continuous Testing әрбір commit/PR кезінде CI/CD ішінде автоматты түрде үздіксіз орындалып, қателерді бірден анықтайды.
