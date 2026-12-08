# run 48094703223 stage=recon
date=2026-12-08T15:32:09.344941+00:00
token_len=37 prefix=KGAT_



## stage_recon.log (4081B)
RUN: /usr/bin/python3 /home/runner/work/generalist-gaming-agent/generalist-gaming-agent/scripts/kaggle_client.py recon
token prefix: KGAT_ len: 37

### competitions/list -> 200 (3071B)
[{"titleNullable":"Generalist Gaming Agent","urlNullable":"https://www.kaggle.com/competitions/generalist-gaming-agent","descriptionNullable":"Build an agent that can play unfamiliar games","organizationNameNullable":"GARC (Generalist Agent Research Collective)","categoryNullable":"Research","rewardNullable":"50,000 Usd","maxTeamSizeNullable":5,"evaluationMetricNullable":"Gaming generalist evaluation ","licenseNameNullable":"MIT","id":165501,"ref":"https://www.kaggle.com/competitions/generalist-gaming-agent","title":"Generalist Gaming Agent","hasTitle":true,"url":"https://www.kaggle.com/competitions/generalist-gaming-agent","hasUrl":true,"description":"Build an agent that can play unfamiliar games","hasDescription":true,"organizationName":"GARC (Generalist Agent Research Collective)","hasOrganizationName":true,"organizationRef":"","hasOrganizationRef":false,"category":"Research","hasCate

### competitions/view -> 404 (5573B)


<!DOCTYPE html>
<html lang="en">

<head>
  <title>Kaggle: Your Home for Data Science</title>
  <meta charset="utf-8" />
    <meta name="robots" content="index, follow" />
  <meta name="description" content="Discover what actually works in AI. Join millions of builders, researchers, and labs evaluating agents, models, and frontier technology through crowdsourced benchmarks, competitions, and hackathons." />
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0, minimum-scale=1.0">
  <meta name="theme-color" content="#008ABC" />
  <script nonce="A5o680HMgSUvSZ/tm0GyuA==" type="text/javascript">
    window["pageRequestStartTime"] = 1796743928494;
    window["pageRequestEndTime"] = 1796743928502;
    window["initialPageLoadStartTime"] = new Date().getTime();
  </script>
  <script nonce="A5o680HMgSUvSZ/tm0GyuA==" id="gsi-client" src="ht

### kernels/list -> 200 (2010B)
[{"id":0,"ref":"ozertuu/gga-sglang-cache-builder","title":"GGA SGLang Cache Builder","author":"Ertuğrul Özer","slug":"","lastRunTime":"2026-12-08T12:46:57.797Z","language":"","hasLanguage":false,"kernelType":"","hasKernelType":false,"isPrivate":false,"hasIsPrivate":false,"enableGpu":false,"hasEnableGpu":false,"enableTpu":false,"hasEnableTpu":false,"enableInternet":false,"hasEnableInternet":false,"categoryIds":[],"datasetDataSources":[],"kernelDataSources":[],"competitionDataSources":[],"modelDataSources":[],"totalVotes":10,"currentVersionNumber":0,"hasCurrentVersionNumber":false,"dockerImage":"","hasDockerImage":false,"machineShape":"","hasMachineShape":false},{"id":0,"ref":"flexonafft/qwen-you-have-10-minutes-gga","title":"Qwen, You Have 10 Minutes | GGA","author":"Igor Zharov","slug":"","lastRunTime":"2026-12-08T13:14:49.957Z","language":"","hasLanguage":false,"kernelType":"","hasKer

### ListKernels(internal) -> 400 (126B)
{"error":{"code":400,"message":"ListKernelsRequest.KernelFilterCriteria.ListRequest is required","status":"INVALID_ARGUMENT"}}

### submissions/list -> 200 (2B)
[]

### kernels/output -> 200 (7482B)
{"logNullable":"[{\u0022stream_name\u0022:\u0022stderr\u0022,\u0022time\u0022:5.280881138,\u0022data\u0022:\u0022/usr/local/lib/python3.13/dist-packages/mistune.py:435: SyntaxWarning: invalid escape sequence \u0027\\\\|\u0027\\n\u0022}\n,{\u0022stream_name\u0022:\u0022stderr\u0022,\u0022time\u0022:5.280948071,\u0022data\u0022:\u0022  cells[i][c] = re.sub(\u0027\\\\\\\\\\\\\\\\\\\\|\u0027, \u0027|\u0027, cell)\\n\u0022}\n,{\u0022stream_name\u0022:\u0022stderr\u0022,\u0022time\u0022:5.944821331,\u0022data\u0022:\u0022/usr/local/lib/python3.13/dist-packages/nbconvert/filters/filter_links.py:36: SyntaxWarning: invalid escape sequence \u0027\\\\_\u0027\\n\u0022}\n,{\u0022stream_name\u0022:\u0022stderr\u0022,\u0022time\u0022:5.944996167,\u0022data\u0022:\u0022  text = re.sub(r\u0027_\u0027, \u0027\\\\_\u0027, text) # Escape underscores in display text\\n\u0022}\n,{\u0022stream_name\u0022:\u002
