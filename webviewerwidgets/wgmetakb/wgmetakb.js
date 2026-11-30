widgetGenerators['metakb'] = {
    variant: {
        width: 1000,
        height: 300,
	categories: ['clinical'],
        function: function (div, row, tabName) {
            let records = getWidgetData(tabName, 'metakb', row, 'assertions');
            if (typeof records === 'string' && records.trim()) {
                try {
                    records = JSON.parse(records);
                } catch (error) {
                    const message = getEl('span');
                    message.textContent = 'Could not read MetaKB assertions.';
                    addEl(div, message);
                    return;
                }
            }
            if (!Array.isArray(records) || records.length === 0) {
                const message = getEl('span');
                message.classList.add('nodata');
                message.textContent = 'No matching MetaKB assertions';
                addEl(div, message);
                return;
            }

            const allowed = ['https://civicdb.org/', 'https://moalmanac.org/'];
            function link(text, url) {
                if (typeof url !== 'string' || !allowed.some(p => url.startsWith(p))) {
                    return getTn(text || '');
                }
                const a = getEl('a');
                a.href = url;
                a.target = '_blank';
                a.rel = 'noopener noreferrer';
                a.textContent = text;
                return a;
            }

            const table = getWidgetTableFrame();
            const headers = ['Type', 'Variant', 'Disease', 'Therapy', 'Effect', 'Direction', 'Evidence', 'Stars', 'Match', 'Sources'];
            const widths = ['9%', '10%', '15%', '13%', '11%', '7%', '11%', '5%', '6%', '13%'];
            addEl(table, getWidgetTableHead(headers, widths));
            const body = getEl('tbody');
            for (const r of records) {
                const sources = getEl('div');
                for (const s of r.sources || []) {
                    const line = getEl('div');
                    addEl(line, link(s.id, s.url));
                    if (s.evidence_level) {
                        addEl(line, getTn(` (${s.evidence_level})`));
                    }
                    addEl(sources, line);
                }
                const evidence = r.evidence_level ? `${r.evidence} (${r.evidence_level})` : r.evidence;
                addEl(body, elementsToWidgetTr([
                    r.category, r.variant, r.disease, r.therapy || '', r.predicate, r.direction,
                    evidence || '', r.stars === null ? '' : String(r.stars), r.match_type, sources,
                ]));
            }
            addEl(table, body);
            addEl(div, table);
        },
    },
};
