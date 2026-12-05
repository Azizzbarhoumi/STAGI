/** CU24 (organisme): the interviews of the organisme, cancel or mark as finished. */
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

export default function OrgInterviewsPage() {
  const list = useApi(() => call(api.GET('/organisme/entretiens')));
  const {run, isPending} = useRun();
  const act = async (key: string, action: () => Promise<unknown>, msg: string) => {
    await run(key, action, msg);
    await list.reload();
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.interviews.title} description={t.interviews.orgText} />
      <Loaded state={list} empty={{when: d => !d.length, title: t.interviews.noneTitle, description: t.interviews.noneText}}>
        {rows => (
          <Grid columns={{minWidth: 320, max: 2}} gap={4} align="stretch">
            {rows.map(e => (
              <InterviewCard
                key={e.id}
                e={e}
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
    </VStack>
  );
}
