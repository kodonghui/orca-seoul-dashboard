"""Optional QA: compare real loopback JSON responses with OpenAPI 3.1 schemas.

Uses already-installed PyYAML and jsonschema, never required by the dashboard.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import jsonschema
import yaml
from test_contracts import ContractTests


def main():
    spec=yaml.safe_load(Path('api/openapi.yaml').read_text())
    cases=[('/api/summary','/api/summary'),('/api/metrics?range=1h&group=cpu','/api/metrics'),('/api/usage?range=1h','/api/usage'),('/api/usage/1?range=1h','/api/usage/{bucketId}'),('/api/disk','/api/disk'),('/api/alerts','/api/alerts'),('/api/services/failed','/api/services/failed'),('/api/projects','/api/projects'),('/api/projects/r','/api/projects/{repoId}'),('/api/bots','/api/bots'),('/api/browse/w?path=','/api/browse/{rootId}'),('/api/preview/w?path=hello.txt','/api/preview/{rootId}'),('/api/collector','/api/collector')]
    fixture=ContractTests('test_every_operation_success');fixture.setUp()
    try:
        resolver=jsonschema.RefResolver.from_schema(spec)
        for url,path in cases:
            response,body=fixture.request(url)
            if response.status!=200:raise AssertionError(f'{path}: HTTP {response.status}')
            schema=spec['paths'][path]['get']['responses']['200']['content']['application/json']['schema']
            jsonschema.Draft202012Validator(schema,resolver=resolver).validate(json.loads(body))
    finally:fixture.tearDown()
    print(f'PASS: {len(cases)} JSON responses match OpenAPI 3.1 schemas; image is checked separately')


if __name__=='__main__':main()
