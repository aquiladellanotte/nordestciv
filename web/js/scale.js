// Size factor for a map that is not the United States (as in the swissciv fork). The city art, banner and
// leaderboard rules were tuned for US metro populations; POP.k multiplies a population before those rules see it
// (nation.json "pop_scale", SPEC section 5 rule 4). Displayed populations stay the real ones. main.js sets it
// before the first frame.
export const POP = { k: 1 };
