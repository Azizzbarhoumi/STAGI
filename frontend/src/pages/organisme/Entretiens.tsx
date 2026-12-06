/**
 * Organisme interviews, two tabs kept in the URL (?onglet=entretenus):
 * - Entretiens (CU24): the slots proposed and the interviews, cancel or mark as finished after their date;
 * - Candidats entretenus (CU25): the candidates whose interview is finished, to open and accept (CU52) or refuse (CU50).
 */
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {TabList, Tab} from '@astryxdesign/core/TabList';
import {useSearchParams} from 'react-router';
import {api, call, type Schemas} from '../../api/client';
import {formatDateTime} from '../../lib/dates';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {DecisionButtons} from '../../components/DecisionButtons';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {InterviewCard} from '../../components/InterviewCard';
import {Loaded} from '../../components/States';

type Onglet = 'entretiens' | 'entretenus';

export default function OrgInterviewsPage() {
  const [params, setParams] = useSearchParams();
  const tab: Onglet = params.get('onglet') === 'entretenus' ? 'entretenus' : 'entretiens';
  return (
    <VStack gap={5}>
      <PageHeader title={t.interviews.title} description={tab === 'entretiens' ? t.interviews.orgText : t.interviews.interviewedText} />
      <TabList value={tab} onChange={v => setParams(v === 'entretenus' ? {onglet: 'entretenus'} : {}, {replace: true})} hasDivider role="tablist">
        <Tab value="entretiens" label={t.interviews.tabInterviews} />
        <Tab value="entretenus" label={t.interviews.tabInterviewed} />
      </TabList>
      {tab === 'entretiens' ? <Interviews /> : <Interviewed />}
    </VStack>
  );
}

type Row = Schemas['CandidatEntretenuOut'];

/** CU25 Consulter les candidats entretenus. */
function Interviewed() {
  const list = useApi(() => call(api.GET('/organisme/candidats-entretenus')));
  const columns = [
    {
      key: 'candidat',
      header: t.org.candidate,
      renderCell: (r: Row) => (
        <Link href={`/organisme/candidatures/${r.candidature_id}`} weight="semibold">{`${r.etudiant.prenom} ${r.etudiant.nom}`}</Link>
      ),
    },
    {key: 'offre', header: t.interviews.offer, renderCell: (r: Row) => <Text>{r.offre_titre}</Text>},
    {key: 'date', header: t.interviews.interviewDate, renderCell: (r: Row) => formatDateTime(r.date_entretien)},
    {key: 'score', header: t.org.match, renderCell: (r: Row) => <ScoreCell score={r.score_matching} level={niveauMatching(r.score_matching)} hasBar />},
    {key: 'statut', header: t.org.status, renderCell: (r: Row) => <StatusBadge status={candidatureStatut(r.statut)} />},
    {
      key: 'decision',
      header: t.org.decision,
      renderCell: (r: Row) => <DecisionButtons id={r.candidature_id} actions={r.actions_possibles} onDone={() => void list.reload()} />,
    },
    {key: 'open', header: '', renderCell: (r: Row) => <Button label={t.org.openApplication} size="sm" href={`/organisme/candidatures/${r.candidature_id}`} />},
  ];
  return (
    <Loaded state={list} empty={{when: d => !d.length, title: t.interviews.noInterviewedTitle, description: t.interviews.noInterviewedText}}>
      {rows => (
        <Card padding={0}>
          <ResponsiveTable data={rows} columns={columns} idKey="candidature_id" hasHover primaryKey="candidat" />
        </Card>
      )}
    </Loaded>
  );
}

/** CU24: the interviews, cancel or mark as finished. */
function Interviews() {
  const list = useApi(() => call(api.GET('/organisme/entretiens')));
  const {run, isPending} = useRun();
  const act = async (key: string, action: () => Promise<unknown>, msg: string) => {
    await run(key, action, msg);
    await list.reload();
  };
  return (
      <Loaded state={list} empty={{when: d => !d.length, title: t.interviews.noneTitle, description: t.interviews.noneText}}>
        {rows => (
          <Grid columns={{minWidth: 320, max: 2}} gap={4} align="stretch">
            {rows.map(e => (
              <InterviewCard
                key={e.id}
                e={e}
                isOrganisme
                title={
                  <VStack gap={0.5}>
                    <Link href={`/organisme/candidatures/${e.candidature_id}`} weight="semibold">
                      {e.etudiant_nom}
                    </Link>
                    <Text color="secondary">{e.offre_titre}</Text>
                  </VStack>
                }
                actions={
                  <>
                    {e.actions_possibles?.includes('annuler') && (
                      <Button
                        label={t.interviews.cancel}
                        variant="secondary"
                        isLoading={isPending(`a${e.id}`)}
                        onClick={() => void act(`a${e.id}`, () => call(api.POST('/organisme/entretiens/{ent_id}/annuler', {params: {path: {ent_id: e.id}}})), t.interviews.cancelled)}
                      />
                    )}
                    {e.actions_possibles?.includes('terminer') && (
                      <Button
                        label={t.interviews.finish}
                        isLoading={isPending(`f${e.id}`)}
                        onClick={() => void act(`f${e.id}`, () => call(api.POST('/organisme/entretiens/{ent_id}/terminer', {params: {path: {ent_id: e.id}}})), t.interviews.finished)}
                      />
                    )}
                  </>
                }
              />
            ))}
          </Grid>
        )}
      </Loaded>
  );
}
