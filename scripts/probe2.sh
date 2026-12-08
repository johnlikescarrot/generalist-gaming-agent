set -x
source scripts/kaggle_env.sh
kaggle competitions leaderboard generalist-gaming-agent --show --csv 2>&1 | head -40
echo "=== pg ==="
kaggle competitions submissions generalist-gaming-agent --csv 2>&1 | head
echo "=== sample games ==="
head -c 3000 $GGA_DATA/games.json 2>/dev/null || find / -name games.json -path '*gga*' 2>/dev/null | head
