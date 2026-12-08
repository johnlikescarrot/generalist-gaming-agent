## When a reply arrives too late

I tested the same `tap space` suggestion against six controlled states. The request frame was a fixed 16 × 16 array. These are deterministic guard checks, separate from live gameplay.

| Situation | Input to the guard | Result |
|---|---|---|
| Fresh advice | Sent at 2 s, read at 3 s, matching frame | **Accept** |
| Same advice a second time | First read already consumed it | Discard |
| Old advice | Sent at 2 s, read at 15 s | Discard |
| Different crop | Request refers to another game region | Discard |
| Changed scene | Mean absolute pixel difference 0.020, cutoff 0.008 | Discard |
| Previously ineffective move | Move recorded in this screen’s no-op set | Discard |

![Advice age (seconds) · a 13-second reply was discarded](data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI3ODAiIGhlaWdodD0iMjA4IiB2aWV3Qm94PSIwIDAgNzgwIDIwOCI+PHJlY3Qgd2lkdGg9Ijc4MCIgaGVpZ2h0PSIyMDgiIGZpbGw9IiNmNWY5ZjkiLz48ZyBmb250LWZhbWlseT0iQXJpYWwsc2Fucy1zZXJpZiIgZmlsbD0iIzE5MzYzYyI+PHRleHQgeD0iMTgiIHk9IjI3IiBmb250LXNpemU9IjE5Ij5BZHZpY2UgYWdlIChzZWNvbmRzKSDCtyBhIDEzLXNlY29uZCByZXBseSB3YXMgZGlzY2FyZGVkPC90ZXh0Pjx0ZXh0IHg9IjE4IiB5PSI2MSIgZm9udC1zaXplPSIxNCI+QWNjZXB0ZWQgZXhhbXBsZTwvdGV4dD48cGF0aCBkPSJNMjE1IDU2IEg2MTMiIHN0cm9rZT0iI2NkZGFkYiIvPjxwYXRoIGQ9Ik0yMTUgNTYgSDI0MS41MzMzMzMzMzMzMzMzMyIgc3Ryb2tlPSIjMTI2Yjc2IiBzdHJva2Utd2lkdGg9IjUiLz48Y2lyY2xlIGN4PSIyNDEuNTMzMzMzMzMzMzMzMzMiIGN5PSI1NiIgcj0iNSIgZmlsbD0iIzEyNmI3NiIvPjx0ZXh0IHg9IjYzNSIgeT0iNjEiIGZvbnQtc2l6ZT0iMTUiPjE8L3RleHQ+PHRleHQgeD0iMTgiIHk9IjEwNSIgZm9udC1zaXplPSIxNCI+TWF4aW11bSBhbGxvd2VkIGFnZTwvdGV4dD48cGF0aCBkPSJNMjE1IDEwMCBINjEzIiBzdHJva2U9IiNjZGRhZGIiLz48cGF0aCBkPSJNMjE1IDEwMCBINTMzLjQiIHN0cm9rZT0iIzgwOTM5NSIgc3Ryb2tlLXdpZHRoPSI1Ii8+PGNpcmNsZSBjeD0iNTMzLjQiIGN5PSIxMDAiIHI9IjUiIGZpbGw9IiM4MDkzOTUiLz48dGV4dCB4PSI2MzUiIHk9IjEwNSIgZm9udC1zaXplPSIxNSI+MTI8L3RleHQ+PHRleHQgeD0iMTgiIHk9IjE0OSIgZm9udC1zaXplPSIxNCI+UmVqZWN0ZWQgZXhhbXBsZTwvdGV4dD48cGF0aCBkPSJNMjE1IDE0NCBINjEzIiBzdHJva2U9IiNjZGRhZGIiLz48cGF0aCBkPSJNMjE1IDE0NCBINTU5LjkzMzMzMzMzMzMzMzQiIHN0cm9rZT0iI2JjNTgyMyIgc3Ryb2tlLXdpZHRoPSI1Ii8+PGNpcmNsZSBjeD0iNTU5LjkzMzMzMzMzMzMzMzQiIGN5PSIxNDQiIHI9IjUiIGZpbGw9IiNiYzU4MjMiLz48dGV4dCB4PSI2MzUiIHk9IjE0OSIgZm9udC1zaXplPSIxNSI+MTM8L3RleHQ+PHRleHQgeD0iMjE1IiB5PSIxOTkiIGZvbnQtc2l6ZT0iMTIiPjA8L3RleHQ+PHRleHQgeD0iNjAzIiB5PSIxOTkiIGZvbnQtc2l6ZT0iMTIiPjE1PC90ZXh0PjwvZz48L3N2Zz4=)

The discarded 13-second-old reply is the clearest failure case. The guard consumes the suggestion on inspection, so an old command cannot fire later when the scene happens to look familiar again.