import ephem, math, datetime, secrets, socket, sys
from scipy.optimize import differential_evolution

def trun(x):
    return math.trunc(x * 1e10) / 1e10

def parse_utc(text):
    return ephem.Date(datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ"))

def compute_altaz(lat, lon, date_str):
    obs = ephem.Observer()
    obs.date = parse_utc(date_str)
    obs.lat = f"{lat:.10f}"
    obs.lon = f"{lon:.10f}"
    mars = ephem.Mars()
    mars.compute(obs)
    return trun(math.degrees(mars.alt)), trun(math.degrees(mars.az))

def solve(target_alt, target_az, date_str):
    def loss(params):
        lat, lon = params
        alt, az = compute_altaz(lat, lon, date_str)
        return (alt - target_alt)**2 + (az - target_az)**2
    
    # 여러 seed로 시도
    for seed in [42, 0, 7, 13, 99]:
        result = differential_evolution(
            loss, [(-90, 90), (-180, 180)],
            maxiter=500, tol=1e-14, seed=seed,
            popsize=15, workers=1, mutation=(0.5, 1.5), recombination=0.9
        )
        lat, lon = result.x
        found_alt, found_az = compute_altaz(lat, lon, date_str)
        if found_alt == target_alt and found_az == target_az:
            return lat, lon
    
    return lat, lon  # best effort

# 서버 주소 인자로 받기
host = sys.argv[1] if len(sys.argv) > 1 else "host8.dreamhack.games"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 17791

import subprocess, re

def readline(proc):
    return proc.stdout.readline().decode().strip()

proc = subprocess.Popen(
    ["nc", host, str(port)],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
)

def send(line):
    proc.stdin.write((line + "\n").encode())
    proc.stdin.flush()

for i in range(10):
    round_line = readline(proc)
    print(f"server: {round_line}")
    date_str = readline(proc)
    print(f"date: {date_str}")
    alt_str = readline(proc)
    az_str = readline(proc)
    target_alt = float(alt_str)
    target_az = float(az_str)
    print(f"alt={target_alt} az={target_az}")
    
    lat, lon = solve(target_alt, target_az, date_str)
    print(f"answer: lat={lat:.10f} lon={lon:.10f}")
    
    _ = readline(proc)  # "latitude > " prompt
    send(f"{lat:.10f}")
    _ = readline(proc)  # "longitude > " prompt
    send(f"{lon:.10f}")

# flag
import time
time.sleep(0.5)
remaining = proc.stdout.read().decode()
print("Result:", remaining)
