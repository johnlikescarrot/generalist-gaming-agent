# 4. Serve — required last cell; unconditional (local runs write the placeholder
# submission.parquet, the competition rerun plays all 32 games through this server).
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

server = GGAInferenceServer()
server.run()
