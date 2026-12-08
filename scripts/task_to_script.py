#!/usr/bin/env python3
import json, sys
task = json.load(open(sys.argv[1]))
lines = ["#!/bin/bash", "set -x"]
lines += task.get("commands", [])
open(sys.argv[2], "w").write("\n".join(lines) + "\n")
