/** CU30 Modérer les signalements: decide (founded or not), with an optional sanction; the author is notified. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {Switch} from '@astryxdesign/core/Switch';
import {Selector} from '@astryxdesign/core/Selector';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {signalementStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';
import {reportColumns} from '../commun/Signalements';

type S = Schemas['SignalementOut'];
type Sanction = 'AUCUNE' | 'SUSPENDRE_OFFRE' | 'SUSPENDRE_COMPTE';

export default function AdminSignalementsPage() {
  const [statut, setStatut] = useState('OUVERT');
  const list = useApi(() => call(api.GET('/admin/signalements', {params: {query: {statut: statut || undefined}}})), [statut]);
  const {run, isPending} = useRun();
  const [treating, setTreating] = useState<S | null>(null);
  const [fonde, setFonde] = useState(true);
  const [sanction, setSanction] = useState<Sanction>('AUCUNE');
  const sanctions: Sanction[] = treating?.cible_type === 'OFFRE' ? ['AUCUNE', 'SUSPENDRE_OFFRE'] : treating?.cible_type === 'UTILISATEUR' ? ['AUCUNE', 'SUSPENDRE_COMPTE'] : ['AUCUNE'];
  const columns = [
    ...reportColumns(),
    {key: 'auteur', header: t.admin.author, renderCell: (s: S) => <Text>{s.auteur_nom ?? '–'}</Text>},
    {
      key: 'traiter',
      header: '',
      renderCell: (s: S) =>
        s.statut === 'OUVERT' && (
          <Button
            label={t.admin.treat}
            size="sm"
            variant="primary"
            onClick={() => {
              setFonde(true);
              setSanction('AUCUNE');
              setTreating(s);
            }}
          />
        ),
    },
  ];
  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.reportsTitle} description={t.admin.reportsText} />
      <SegmentedControl label={t.admin.filter} value={statut} onChange={setStatut}>
        {['OUVERT', 'TRAITE', 'REJETE', ''].map(f => (
          <SegmentedControlItem key={f || 'all'} value={f} label={f ? signalementStatut(f).label : t.common.all} />
        ))}
      </SegmentedControl>
      <Loaded state={list} empty={{when: d => !d.length, title: t.admin.noReportsTitle}}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={columns} idKey="id" />
          </Card>
        )}
      </Loaded>
      <ConfirmDialog
        isOpen={!!treating}
        title={t.admin.treatTitle}
        text={treating ? `${treating.cible_libelle} : ${treating.motif}` : undefined}
        actionLabel={t.admin.treat}
        isDestructive={false}
        isPending={isPending('treat')}
        reason={{label: t.admin.decision, isRequired: true}}
        onCancel={() => setTreating(null)}
        onConfirm={async decision => {
          if (!treating) return;
          await run(
            'treat',
            () => call(api.POST('/admin/signalements/{sig_id}/traiter', {params: {path: {sig_id: treating.id}}, body: {fonde, decision: decision ?? '', sanction: fonde ? sanction : 'AUCUNE'}})),
            t.admin.treated,
          );
          setTreating(null);
          await list.reload();
        }}>
        <Switch label={t.admin.founded} value={fonde} onChange={setFonde} />
        {fonde && sanctions.length > 1 && (
          <Selector label={t.admin.sanction} value={sanction} onChange={v => setSanction((v ?? 'AUCUNE') as Sanction)} options={sanctions.map(s => ({value: s, label: t.admin.sanctions[s]}))} />
        )}
      </ConfirmDialog>
    </VStack>
  );
}
