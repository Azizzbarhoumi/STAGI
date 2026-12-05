/** CU21 Rechercher des profils étudiants visibles. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Selector} from '@astryxdesign/core/Selector';
import {api, call} from '../../api/client';
import {useApi, useDebounced} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {MODE_STAGE} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {SkillChip} from '../../components/SkillChip';
import {Loaded} from '../../components/States';

export default function ProfilsPage() {
  const [q, setQ] = useState('');
  const [competence, setCompetence] = useState('');
  const [ville, setVille] = useState('');
  const query = useDebounced(q);
  const refs = useApi(() => call(api.GET('/referentiels')));
  const list = useApi(
    () => call(api.GET('/organisme/profils', {params: {query: {q: query.trim() || undefined, competence: competence || undefined, ville: ville || undefined}}})),
    [query, competence, ville],
  );
  const opts = (l: {libelle: string}[] | undefined, all: string) => [{value: '', label: all}, ...(l ?? []).map(r => ({value: r.libelle, label: r.libelle}))];
  return (
    <VStack gap={5}>
      <PageHeader title={t.org.profilesTitle} description={t.org.profilesText} />
      <Grid columns={{minWidth: 220, max: 3}} gap={3} align="end">
        <TextInput label={t.common.search} value={q} onChange={setQ} placeholder={t.org.profilesSearch} startIcon="search" hasClear />
        <Selector label={t.offers.skill} value={competence} onChange={v => setCompetence(v ?? '')} options={opts(refs.data?.competences, t.offers.anySkill)} hasSearch />
        <Selector label={t.offers.city} value={ville} onChange={v => setVille(v ?? '')} options={opts(refs.data?.villes, t.offers.anyCity)} />
      </Grid>
      <Loaded state={list} empty={{when: d => !d.length, title: t.org.noProfilesTitle}}>
        {rows => (
          <Grid columns={{minWidth: 320, max: 2}} gap={4} align="stretch">
            {rows.map(p => (
              <Card key={p.etudiant.id}>
                <VStack gap={2}>
                  <Heading level={2}>{`${p.etudiant.prenom} ${p.etudiant.nom}`}</Heading>
                  <Text color="secondary">{[p.etudiant.etablissement, p.etudiant.niveau, p.etudiant.filiere, p.etudiant.ville].filter(Boolean).join(' · ')}</Text>
                  {p.disponibilite && (p.disponibilite.date_debut_dispo || p.disponibilite.mode_stage) && (
                    <Text>
                      {[
                        p.disponibilite.mode_stage ? MODE_STAGE[p.disponibilite.mode_stage] : null,
                        p.disponibilite.date_debut_dispo && p.disponibilite.date_fin_dispo
                          ? t.org.availableFrom(formatDate(p.disponibilite.date_debut_dispo), formatDate(p.disponibilite.date_fin_dispo))
                          : null,
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </Text>
                  )}
                  <HStack gap={2} wrap="wrap">
                    {p.competences.map(s => (
                      <SkillChip key={s} label={s} />
                    ))}
                  </HStack>
                </VStack>
              </Card>
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
