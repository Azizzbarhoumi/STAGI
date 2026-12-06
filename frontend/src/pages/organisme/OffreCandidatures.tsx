/**
 * Prototype screen 3. CU23 Consulter les candidatures, sorted by score, with CU48 Rechercher et filtrer (name or
 * skill, status, minimum score, sort; kept in the URL) and the decisions CU49 Présélectionner, CU52 Accepter, CU50 Refuser.
 */
import {useEffect, useState} from 'react';
import {useParams, useSearchParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Grid} from '@astryxdesign/core/Grid';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Selector} from '@astryxdesign/core/Selector';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useDebounced} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {DecisionButtons} from '../../components/DecisionButtons';
import {AiUnavailableBanner, EmptyState, Loaded} from '../../components/States';

type Row = Schemas['CandidatureOrganismeOut'];
type Statut = 'EN_ATTENTE' | 'PRESELECTIONNEE' | 'ACCEPTEE' | 'REFUSEE' | 'RETIREE';

const STATUTS: Statut[] = ['EN_ATTENTE', 'PRESELECTIONNEE', 'ACCEPTEE', 'REFUSEE', 'RETIREE'];
const SEUILS = [50, 60, 70, 80, 90];
const FILTRES = ['q', 'statut', 'score_min', 'tri'] as const;

export default function OffreCandidaturesPage() {
  const id = Number(useParams().id);
  const path = {params: {path: {offre_id: id}}};
  const offre = useApi(() => call(api.GET('/organisme/offres/{offre_id}', path)), [id]);
  // CU48: the filters live in the URL, so a filtered list can be reloaded, shared or reached with Back
  const [params, setParams] = useSearchParams();
  const statut = (STATUTS as string[]).includes(params.get('statut') ?? '') ? (params.get('statut') as Statut) : undefined;
  const scoreMin = SEUILS.includes(Number(params.get('score_min'))) ? Number(params.get('score_min')) : undefined;
  const tri = params.get('tri') === 'date' ? 'date' : 'score';
  const [text, setText] = useState(params.get('q') ?? '');
  const q = useDebounced(text.trim());
  const setFilter = (key: (typeof FILTRES)[number], value: string | undefined) =>
    setParams(
      prev => {
        const next = new URLSearchParams(prev);
        if (value) next.set(key, value);
        else next.delete(key);
        return next;
      },
      {replace: true},
    );
  useEffect(() => {
    if (q !== (params.get('q') ?? '')) setFilter('q', q || undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);
  const isFiltered = !!(params.get('q') || statut || scoreMin !== undefined);
  const reset = () => {
    setText('');
    setParams(prev => {
      const next = new URLSearchParams(prev);
      FILTRES.forEach(k => next.delete(k));
      return next;
    }, {replace: true});
  };
  const query = {q: params.get('q') || undefined, statut, score_min: scoreMin, tri: tri as 'score' | 'date'};
  const apps = useApi(() => call(api.GET('/organisme/offres/{offre_id}/candidatures', {params: {path: {offre_id: id}, query}})), [id, params.toString()]);
  const total = useApi(() => call(api.GET('/organisme/offres/{offre_id}/candidatures', path)), [id]);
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
      renderCell: (a: Row) => <DecisionButtons id={a.id} actions={a.actions_possibles} blocked={a.acceptation_bloquee} onDone={() => void apps.reload()} />,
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
      <Grid columns={{minWidth: 200, max: 4}} gap={3}>
        <TextInput label={t.org.search} value={text} onChange={setText} placeholder={t.org.searchPlaceholder} startIcon="search" hasClear />
        <Selector
          label={t.org.statusFilter}
          value={statut ?? ''}
          onChange={v => setFilter('statut', v || undefined)}
          options={[{value: '', label: t.org.allStatuses}, ...STATUTS.map(v => ({value: v, label: candidatureStatut(v).label}))]}
        />
        <Selector
          label={t.org.minScore}
          value={scoreMin === undefined ? '' : String(scoreMin)}
          onChange={v => setFilter('score_min', v || undefined)}
          options={[{value: '', label: t.org.anyScore}, ...SEUILS.map(n => ({value: String(n), label: t.org.atLeast(n)}))]}
        />
        <Selector
          label={t.org.sortBy}
          value={tri}
          onChange={v => setFilter('tri', v === 'date' ? 'date' : undefined)}
          options={[
            {value: 'score', label: t.org.sortScore},
            {value: 'date', label: t.org.sortDate},
          ]}
        />
      </Grid>
      <Loaded state={apps} empty={{when: d => !d.length && !isFiltered, title: t.org.noApplicationsTitle, description: t.org.noApplicationsText}}>
        {rows =>
          !rows.length ? (
            <EmptyState title={t.org.noMatchTitle} description={t.org.noMatchText} actions={<Button label={t.org.resetFilters} variant="secondary" onClick={reset} />} />
          ) : (
          <VStack gap={3}>
            {isFiltered && total.data && (
              <Text color="secondary" aria-live="polite">
                {t.org.resultCount(rows.length, total.data.length)}
              </Text>
            )}
            <AiUnavailableBanner ia={rows.find(r => !r.ia.disponible)?.ia} />
            <Card padding={0}>
              <ResponsiveTable data={rows} columns={columns} idKey="id" hasHover primaryKey="candidat" />
            </Card>
          </VStack>
          )
        }
      </Loaded>
    </VStack>
  );
}
