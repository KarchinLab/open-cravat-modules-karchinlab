widgetGenerators['mavedb'] = {
    variant: {
        width: 1000,
        height: 300,
	categories: ['functional'],
        function: function (div, row, tabName) {
            const data = getWidgetData(tabName, 'mavedb', row, 'matches');
            let matches = data;
            if (typeof data === 'string' && data.trim()) {
                try {
                    matches = JSON.parse(data);
                } catch (error) {
                    const message = getEl('span');
                    message.textContent = 'Could not read MaveDB assay results.';
                    addEl(div, message);
                    return;
                }
            }
            if (!Array.isArray(matches) || matches.length === 0) {
                const message = getEl('span');
                message.classList.add('nodata');
                message.textContent = 'No matching MaveDB results';
                addEl(div, message);
                return;
            }

            function accession(text, url) {
                if (typeof url !== 'string' || !url.startsWith('https://www.mavedb.org/score-sets/')) {
                    return getTn(text || '');
                }
                const link = getEl('a');
                link.href = url;
                link.target = '_blank';
                link.rel = 'noopener noreferrer';
                link.textContent = text;
                return link;
            }

            const table = getWidgetTableFrame();
            const headers = ['Score Set', 'Variant', 'Gene', 'Match', 'Score', 'Status', 'SE', 'Additional Scores'];
            const widths = ['23%', '12%', '6%', '12%', '9%', '7%', '9%', '22%'];
            addEl(table, getWidgetTableHead(headers, widths));
            const body = getEl('tbody');
            for (const match of matches) {
                const scoreSet = getEl('div');
                if (match.title) {
                    const title = getEl('div');
                    title.textContent = match.title;
                    addEl(scoreSet, title);
                }
                addEl(scoreSet, accession(match.score_set_urn, match.score_set_url));

                const variant = getEl('div');
                addEl(variant, accession(match.variant_urn, match.variant_url));

                const matchType = getEl('div');
                matchType.textContent = match.match_type;
                if (match.match_type === 'protein') {
                    const protein = getEl('div');
                    protein.textContent = `${match.protein} ${match.protein_change}`;
                    addEl(matchType, protein);
                }

                const extraScores = getEl('div');
                for (const [name, value] of Object.entries(match.extra_scores || {})) {
                    const score = getEl('div');
                    const text = typeof value === 'string' ? value : JSON.stringify(value);
                    score.textContent = `${name}: ${text}`;
                    addEl(extraScores, score);
                }

                addEl(body, elementsToWidgetTr([
                    scoreSet, variant, match.gene, matchType, match.score, match.score_status, match.se, extraScores,
                ]));
            }
            addEl(table, body);
            addEl(div, table);
        },
    },
};
