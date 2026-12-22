"""Local C++ check of the Test61 validator, without Studio or a running MCP."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from templates import FULL, SAVE, arguments
from template_http import order_case

if not __debug__:
    raise RuntimeError('Assertions required')


def header():
    folder = Path(__file__).resolve().parents[2] / 'research' / 'test61'
    patch = (folder / 'engine.patch').read_text(encoding='utf-8')
    part = patch.split('+++ b/tools/server/toolcheck61.h\n', 1)[1].split('\ndiff --git ', 1)[0]
    lines = part.splitlines()[1:]
    assert all(line.startswith('+') for line in lines)
    data = ''.join(line[1:] + '\n' for line in lines).encode()
    assert hashlib.sha256(data).hexdigest() == '5846ef92ade6990b90aceeb2ccee443b645945bfedfe35a1a9c96473dc83951b'
    return data


def main():
    payload = arguments(SAVE, FULL)
    text = {'type': 'string'}
    current = {'type': 'object', 'additionalProperties': False, 'required': ['helper_type'],
               'properties': {'helper_type': text, 'helper_id': text, 'action': text,
                              'config': {'type': 'object'}, 'MandatoryBPS': {'type': 'boolean'},
                              'BestPracticeKey': {'anyOf': [text, {'type': 'null'}]}}}
    # These are variants of a synthetic catalog, not the user's tools/list.
    stale = copy.deepcopy(current)
    del stale['properties']['BestPracticeKey']
    open_catalog = dict(stale, additionalProperties=True)
    no_ack = {k:v for k,v in payload.items() if k != 'BestPracticeKey'}
    mismatch = 'schema_mismatch'
    cases = [('known', current, payload, 'accepted'),
             ('missing_field_closed', stale, payload, mismatch),
             ('missing_field_open', open_catalog, payload, 'accepted'),
             ('omitted_optional', current, no_ack, 'accepted'),
             ('expired_string', current, dict(payload, BestPracticeKey='SYNTHETIC-EXPIRED'), 'accepted'),
             ('string_instead_of_bool', current, dict(payload, MandatoryBPS='false'), mismatch)]
    # Compare exactly the payloads and schemas used in the Windows grammar
    # probes. The final JSON validator sees a complete object, in either order.
    for label in ('key_before', 'key_after', 'declared_order', 'action_early'):
        values, tools = order_case(label)
        schema = tools[1]['function']['parameters']
        cases.append((label, schema, values, 'accepted'))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / 'toolcheck61.h').write_bytes(header())
        source = root / 'probe.cpp'
        source.write_text(r'''
#include <iostream>
#include "toolcheck61.h"
int main() {
    std::string args, schema;
    while (std::getline(std::cin,args) && std::getline(std::cin,schema)) {
        const auto * reason=q4r_tool61::check(args,schema);
        std::cout << (reason ? reason : "accepted") << '\n';
    }
}
''')
        exe = root / 'probe'
        subprocess.run(['c++', '-std=c++17', str(source), '-o', str(exe)], check=True)
        wire = ''.join(json.dumps(a)+'\n'+json.dumps(s)+'\n' for _,s,a,_ in cases)
        rows = subprocess.run([str(exe)], input=wire, text=True, capture_output=True, check=True).stdout.splitlines()
        assert len(rows) == len(cases)
        for actual, (case, _, _, expected) in zip(rows, cases):
            assert actual == expected, (case, actual)
            print('PASS', case, actual)


if __name__ == '__main__':
    main()
