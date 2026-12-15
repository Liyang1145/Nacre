"""Regression checks for local changes in the middle of a sustained desk."""
from engine.project import Project, Track
from engine.voices import voice
def test_legacy_score_omits_variations():
 t=Track(name='I',instrument='ViolinEnsSusVib')
 assert 'variationOffsets' not in t.model_dump()
 assert Track.model_validate_json(t.model_dump_json()).variationOffsets==[]
def test_restore_later_slur_after_insertion():
 old=Track(name='I',instrument='ViolinEnsSusVib',performance='cantabile',
           notes=[(1,69,.9,68),(2,71,.96,69),(7,71,.99,70),(8,73,.99,73),(9,71,.96,71)])
 p=Project(title='演奏位置校验',bpm=91.5,bars=5,tracks=[old])
 new=old.model_copy(deep=True)
 new.notes.insert(2,(3,69,.8,65))
 new.variationOffsets=[(6,-1)]
 new=Track.model_validate_json(new.model_dump_json())
 clock=p.clock()
 for index in [0,3,4]:
  i=index+(index>1)
  assert old.notes[index]==new.notes[i]
  assert voice(old,old.notes[index],index,clock)==voice(new,new.notes[i],i,clock)
def test_variation_after_deletion():
 t=Track(name='II',instrument='ViolinEnsSusVib',performance='cantabile',
         notes=[(1,73,.91,64),(4,69,.98,65),(5,71,.98,63),(6,73,.98,67)])
 p=Project(title='弱奏段',bars=4,bpm=91.5,tracks=[t])
 q=t.model_copy(deep=True)
 q.notes.pop(0);q.variationOffsets=[(4,1)]
 c=p.clock()
 assert voice(q,q.notes[1],1,c)==voice(t,t.notes[2],2,c)
