widgetGenerators['gpnstar'] = {
    variant: {
        width: 470,
        height: 150,
        default_hidden: false,
        function: function (div, row, tabName) {
            const read = key => getWidgetData(tabName, 'gpnstar', row, key);
            const format = value => {
                if (value == null || String(value).trim() === '' ||
                        !Number.isFinite(Number(value))) return null;
                return String(Number(Number(value).toPrecision(6)));
            };
            const signed = format(read('llr'));
            const magnitude = format(read('abs_llr'));
            if (signed === null && magnitude === null) {
                const message = document.createElement('span');
                message.className = 'nodata';
                message.textContent = 'No GPN-Star-M score for this allele';
                div.appendChild(message);
                return;
            }
            const table = getWidgetTableFrame();
            table.appendChild(getWidgetTableHead(['Calibrated LLR', 'Calibrated absolute LLR']));
            const body = document.createElement('tbody');
            body.appendChild(getWidgetTableTr([signed ?? '—', magnitude ?? '—']));
            table.appendChild(body);
            div.appendChild(table);
            table.style.fontFamily = 'inherit';
            table.style.border = 'none';
            table.querySelectorAll('th,td').forEach(cell => {
                cell.style.padding = '6px 10px';
                cell.style.borderColor = '#c7d5df';
                cell.style.textAlign = 'left';
                cell.style.backgroundColor = cell.tagName === 'TH' ? '#e8f1f5' : '#f8fafc';
                cell.style.color = '#173951';
            });
            table.querySelectorAll('td p').forEach(p => {
                p.style.cssText = 'font-size:17px;font-weight:600;line-height:1.2;margin:0';
            });
            const note = document.createElement('div');
            note.style.cssText = 'padding:6px 8px;line-height:1.4;font-size:13px';
            note.textContent = 'More negative LLR suggests stronger constraint. The second score measures magnitude relative to neutral substitutions and can be negative.';
            div.appendChild(note);
        }
    }
};
