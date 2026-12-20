import { Composition } from "remotion";
import { Ballena, DURATION } from "./Video";
import { Avatar, Cover } from "./Extras";
import { Alarma, ALARMA_DUR } from "./alarma/Alarma";
import { AvatarSE, CoverSE } from "./alarma/Extras";
import { Wake, WAKE_DUR } from "./wake/Wake";
import { AvatarEN, CoverEN, AvatarBed } from "./wake/Extras";
import { MD, MD_DUR } from "./md/MD";

export const MyComposition = () => (
  <>
    <Composition id="Ballena" component={Ballena} durationInFrames={DURATION} fps={30} width={1080} height={1920} />
    <Composition id="SueltaElMovil" component={Alarma} durationInFrames={ALARMA_DUR} fps={30} width={1080} height={1920} />
    <Composition id="TakeYourSpot" component={Wake} durationInFrames={WAKE_DUR} fps={30} width={1080} height={1920} />
    <Composition id="MissingDiscipline" component={MD} durationInFrames={MD_DUR} fps={30} width={1080} height={1920} />
    <Composition id="AvatarBed" component={AvatarBed} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="AvatarEN" component={AvatarEN} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="CoverEN" component={CoverEN} durationInFrames={1} fps={30} width={1080} height={1920} />
    <Composition id="AvatarSE" component={AvatarSE} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="CoverSE" component={CoverSE} durationInFrames={1} fps={30} width={1080} height={1920} />
    <Composition id="Avatar" component={Avatar} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="Cover" component={Cover} durationInFrames={1} fps={30} width={1080} height={1920} />
  </>
);
