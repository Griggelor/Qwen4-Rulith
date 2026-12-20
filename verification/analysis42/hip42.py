"""Sparse host observations for a single Test42 process. Never export arbitrary log text."""
import re

MARKER = re.compile(r'\bQ4R_(DRAFT42|MUSE42_(?:VERIFY_LAUNCH|TAIL_LAUNCH|PREFILL_LAUNCH|CHECK|PREFILL_CHECK))\b')
ITEM = re.compile(r'(?:^|\s)([A-Za-z_][A-Za-z0-9_]*)=([^\s]+)')
SHAPES = (512, 1024, 2048)


class Host:
    def __init__(self):
        self.depth = None
        self.launch = {}
        self.mode = None
        self.checks = []
        self.checked = {}
        self.diagnostic = False

    def observe(self, line):
        match = MARKER.search(line)
        if not match:
            return
        tag = match[1]
        pairs = ITEM.findall(line[match.end():])
        raw = dict(pairs)
        check = tag.endswith('_CHECK')
        self.diagnostic |= check

        def require(condition):
            if not condition:
                raise ValueError('inconsistent Test42 observation')

        def fields(keys):
            require(set(raw) == set(keys.split()))
            require(all(re.fullmatch(r'[0-9]{1,18}', x) for x in raw.values()))
            return {k: int(v) for k, v in raw.items()}

        require(len(raw) == len(pairs))
        if tag == 'DRAFT42':
            d = fields('schema active')
            require(self.depth is None and d['schema'] == 1 and d['active'] in (0, 1))
            self.depth = d['active']
            return
        kind = 'panel' if 'PREFILL' in tag else 'tail' if 'TAIL' in tag else 'verify'
        if check:
            if raw == {'skipped': 'capture', 'fallback': '1'}:
                self.checks.append(dict(kind=kind, capture_fallback=True))
                return
            if raw.get('pass') == '0':
                d = fields('pass rows projection')
                require(d['projection'] in (0, 1))
                self.checks.append(dict(kind=kind, **d))
                raise ValueError('device mismatch')
            d = fields('pass rows pairs mode' if kind == 'verify' else 'pass rows pairs')
            require(d['pass'] == 1)
            key = (kind, d['rows'])
            require(key in self.launch and self.launch[key]['launches'] == d['pairs'])
            require(d.get('mode') == self.launch[key].get('mode'))
            require(self.checked.get(key, 0) < d['pairs'])
            self.checked[key] = d['pairs']
            self.checks.append(dict(kind=kind, **d))
            return
        if kind == 'verify':
            d = fields('rows mode launches')
            require(2 <= d['rows'] <= 8 and d['mode'] in (1, 2, 3) and self.mode in (None, d['mode']))
            self.mode = d['mode']
        elif kind == 'tail':
            d = fields('rows launches')
            require(128 <= d['rows'] <= 2048 and d['rows'] not in SHAPES)
        else:
            d = fields('rows tile lds launches')
            require(d['rows'] in SHAPES and d['tile'] == 128 and d['lds'] == 56832)
        # Tail uses a single counter for all irregular shapes.
        key = (kind, 0 if kind == 'tail' else d['rows'])
        require(d['launches'] > self.launch.get(key, {}).get('launches', 0))
        self.launch[key] = dict(kind=kind, **d)

    def report(self):
        return dict(draft_active=self.depth, last_launch_reports=list(self.launch.values()),
                    checks=self.checks, diagnostic=self.diagnostic)
