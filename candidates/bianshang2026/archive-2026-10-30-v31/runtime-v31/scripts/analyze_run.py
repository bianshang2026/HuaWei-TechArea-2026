"""Offline public-trace analysis. Does not invoke JiuwenSwarm or a model."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from career_sim_runner.harness import analyze_events, atomic_json


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--events',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=analyze_events(args.events)
    if args.output:
        atomic_json(args.output,result)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
