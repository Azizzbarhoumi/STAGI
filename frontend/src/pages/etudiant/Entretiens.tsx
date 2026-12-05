/** CU24 (étudiant): confirm or cancel the planned interviews. */
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {api, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {InterviewCard} from '../../components/InterviewCard';
import {Loaded} from '../../components/States';

export default function StudentInterviewsPage() {
  const list = useApi(() => call(api.GET('/etudiant/entretiens')));
  const {run, isPending} = useRun();
  const act = async (key: string, action: () => Promise<unknown>, msg: string) => {
    await run(key, action, msg);
    await list.reload();
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.interviews.title} description={t.interviews.studentText} />
      <Loaded state={list} empty={{when: d => !d.length, title: t.interviews.noneTitle, description: t.interviews.noneText}}>
        {rows => (
          <Grid columns={{minWidth: 320, max: 2}} gap={4} align="stretch">
            {rows.map(e => (
              <InterviewCard
                key={e.id}
                e={e}
                title={
                  <VStack gap={0.5}>
                    <Link href={`/etudiant/candidatures/${e.candidature_id}`} weight="semibold">
                      {e.offre_titre}
                    </Link>
                    <Text color="secondary">{e.organisme_nom}</Text>
                  </VStack>
                }
                actions={
                  <>
                    {e.actions_possibles?.includes('annuler') && (
                      <Button
                        label={t.interviews.cancel}
                        variant="secondary"
                        isLoading={isPending(`a${e.id}`)}
                        onClick={() => void act(`a${e.id}`, () => call(api.POST('/etudiant/entretiens/{ent_id}/annuler', {params: {path: {ent_id: e.id}}})), t.interviews.cancelled)}
                      />
                    )}
                    {e.actions_possibles?.includes('confirmer') && (
                      <Button
                        label={t.interviews.confirm}
                        variant="primary"
                        isLoading={isPending(`c${e.id}`)}
                        onClick={() => void act(`c${e.id}`, () => call(api.POST('/etudiant/entretiens/{ent_id}/confirmer', {params: {path: {ent_id: e.id}}})), t.interviews.confirmed)}
                      />
                    )}
                  </>
                }
              />
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
