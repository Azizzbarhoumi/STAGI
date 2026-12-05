/** CU14: the history of an application (each status change, who made it and when). */
import {List, ListItem} from '@astryxdesign/core/List';
import {Text} from '@astryxdesign/core/Text';
import type {Schemas} from '../api/client';
import {formatDateTime} from '../lib/dates';
import {libelleStatut} from '../lib/status';
import {t} from '../lib/i18n';

export function History({rows}: {rows: Schemas['HistoriqueOut'][]}) {
  return (
    <List density="compact" hasDividers>
      {rows.map((h, i) => (
        <ListItem
          key={i}
          label={h.ancien_statut ? `${libelleStatut(h.ancien_statut)} → ${libelleStatut(h.nouveau_statut)}` : libelleStatut(h.nouveau_statut)}
          description={<Text type="supporting" color="secondary">{`${formatDateTime(h.date)} · ${t.applications.actor(h.acteur)}`}</Text>}
        />
      ))}
    </List>
  );
}
