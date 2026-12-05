/** Prototype screen 3. CU23 Examiner et décider: applications sorted by score, Présélectionner / Accepter / Refuser. */
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {DecisionButtons} from '../../components/DecisionButtons';
import {AiUnavailableBanner, Loaded} from '../../components/States';

type Row = Schemas['CandidatureOrganismeOut'];

export default function OffreCandidaturesPage() {
  const id = Number(useParams().id);
  const path = {params: {path: {offre_id: id}}};
  const offre = useApi(() => call(api.GET('/organisme/offres/{offre_id}', path)), [id]);
  const apps = useApi(() => call(api.GET('/organisme/offres/{offre_id}/candidatures', path)), [id]);
  const columns = [
    {key: 'rang', header: t.org.rank, renderCell: (a: Row) => <Text weight="bold">{a.rang ? String(a.rang) : '–'}</Text>},
    {
      key: 'candidat',
      header: t.org.candidate,
      renderCell: (a: Row) => (
        <VStack gap={0.5}>
          <Link href={`/organisme/candidatures/${a.id}`} weight="semibold">{`${a.etudiant.prenom} ${a.etudiant.nom}`}</Link>
          <Text type="supporting" color="secondary">
            {[a.etudiant.etablissement, a.etudiant.niveau, a.etudiant.filiere].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'score', header: t.org.match, renderCell: (a: Row) => <ScoreCell score={a.score_matching} level={niveauMatching(a.score_matching)} hasBar />},
    {key: 'statut', header: t.org.status, renderCell: (a: Row) => <StatusBadge status={candidatureStatut(a.statut)} />},
    {key: 'date', header: t.org.sent, renderCell: (a: Row) => formatDateTime(a.date_depot)},
    {
      key: 'decision',
      header: t.org.decision,
      renderCell: (a: Row) => <DecisionButtons id={a.id} actions={a.actions_possibles} onDone={() => void apps.reload()} />,
    },
    {key: 'open', header: '', renderCell: (a: Row) => <Button label={t.org.openApplication} size="sm" href={`/organisme/candidatures/${a.id}`} />},
  ];
  return (
    <VStack gap={5}>
      <PageHeader
        title={offre.data ? t.org.applicationsTitle(offre.data.titre) : t.org.applications}
        description={t.org.applicationsText}
        actions={
          <>
            <Button label={t.org.recommended} variant="secondary" href={`/organisme/offres/${id}/recommandes`} />
            <Button label={t.common.back} variant="ghost" href="/organisme/offres" />
          </>
        }
      />
      <Loaded state={apps} empty={{when: d => !d.length, title: t.org.noApplicationsTitle, description: t.org.noApplicationsText}}>
        {rows => (
          <VStack gap={3}>
            <AiUnavailableBanner ia={rows.find(r => !r.ia.disponible)?.ia} />
            <Card padding={0}>
              <ResponsiveTable data={rows} columns={columns} idKey="id" hasHover primaryKey="candidat" />
            </Card>
          </VStack>
        )}
      </Loaded>
    </VStack>
  );
}
