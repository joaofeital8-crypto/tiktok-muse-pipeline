name: Gerar Pacote TikTok Trends EUA
on:
  workflow_dispatch:
permissions:
  contents: write
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - env:
          APIFY_TOKEN: ${{ secrets.APIFY_TOKEN }}
        run: |
          pip install -q requests beautifulsoup4 reportlab edge-tts
          C=$(git log --grep="Update coletor_tiktok.py" -n 1 --skip=1 --format="%H" -- coletor_tiktok.py)
          [ -n "$C" ] && git checkout $C -- coletor_tiktok.py || true
          cat << 'EOF' > fix.py
          s = open("coletor_tiktok.py").read()
          s = s.replace("({v['likes']:,})\"", "({v['likes']:,})\" if v else \"N/D\"")
          s = s.replace("\"NOITE\" if (NOW.hour >= 18 or NOW.hour <= 4) else \"TARDE\"", "\"NOITE\"")
          s = s.replace("\"tiktok trends\")", "\"tiktok trends\", \"steps\", \"starter\", \"competitors\", \"agency\", \"erp\", \"sourdough\", \"viral idea\", \"marketing agent\", \"how to\", \"guide\", \"tips\", \"strategy\", \"free\", \"trial\")")
          s = s.replace("def cascata_br(pool, fn):", "def cascata_br(pool, fn, ml=0):")
          s = s.replace("if vid.isdigit()", "if likes >= ml and vid.isdigit()")
          s = s.replace("cascata_br(sub, lambda dt: True)", "cascata_br(sub, lambda dt: True, 100000) or cascata_br(sub, lambda dt: True, 10000)")
          s = s.replace("cascata_br(pool, lambda dt: dt >= LIM24) or cascata_br(pool, lambda dt: True)", "cascata_br(pool, lambda dt: dt >= LIM24, 10000) or cascata_br(pool, lambda dt: True, 100000)")
          s = s.replace("cascata_br(ptb, lambda dt, y=a: dt.year == y) or cascata_br(ptb, lambda dt, y=a: dt.year <= y + 1)", "cascata_br(ptb, lambda dt, y=a: dt.year == y and dt.month == NOW.month, 200000) or cascata_br(ptb, lambda dt, y=a: dt.year == y, 100000)")
          s = s.replace("for _ in range(12500):", "for _ in range(16500):")
          open("coletor_tiktok.py", "w").write(s)
          EOF
          sed -i 's/^          //' fix.py
          python3 fix.py && rm -f fix.py
          python3 coletor_tiktok.py
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@github.com"
          git add coletor_tiktok.py saida/ && git commit -m "Pacote EUA 100% concluido" && git push
