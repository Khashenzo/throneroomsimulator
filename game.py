import pygame
import random
import datetime
import sys

pygame.init()

# -- CONFIG ---------------------------------------------------------------
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Throne Room Simulator")
fullscreen = False

def toggle_fullscreen():
    global screen, fullscreen
    fullscreen = not fullscreen
    if fullscreen:
        info = pygame.display.Info()
        screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))

game_surf = pygame.Surface((WIDTH, HEIGHT))

# -- ASSETS ---------------------------------------------------------------
king_img     = pygame.image.load("king.png").convert_alpha()
advisor_img  = pygame.image.load("advisor.png").convert()
advisor_img.set_colorkey((0,0,0))
villager_img = pygame.image.load("villager.png").convert_alpha()

scroll_img   = pygame.image.load("scroll.png").convert()
scroll_img.set_colorkey((0, 0, 0))

throne_bg    = pygame.image.load("throne_room.png").convert()
map_bg       = pygame.image.load("kingdom_map.png").convert()

# -- FONTS ---------------------------------------------------------------
medieval_big   = pygame.font.Font("medieval.ttf", 28)
medieval_small = pygame.font.Font("medieval.ttf", 20)

# -- STATE ---------------------------------------------------------------
kingdom_stats = {"Gold": 100, "Happiness": 50, "Food": 75}
advisor_trust = 50

# Villager requests (base)
base_requests = [
    {"text": "A villager asks for gold to fix his roof.", 
     "effect": {"Gold": -10, "Happiness": +5, "Trust": +2}},
    {"text": "A merchant offers food for tax relief.",    
     "effect": {"Gold": -5,  "Food": +10,   "Trust": +1}},
    {"text": "A bard wants coins to sing in the square.", 
     "effect": {"Gold": -2,  "Happiness": +8, "Trust": +3}},
]

# Villager requests (seasonal)
seasonal_requests = {
    "Spring": [
        {"text": "Plant saplings along the palace avenue.", 
         "effect": {"Gold": -15, "Happiness": +10, "Trust": +5}},
    ],
    "Summer": [
        {"text": "Fund a traveling joust tournament.",    
         "effect": {"Gold": -20, "Happiness": +15, "Trust": +4}},
    ],
    "Autumn": [
        {"text": "Host a grand harvest festival.",       
         "effect": {"Gold": -25, "Happiness": +20, "Trust": +6}},
    ],
    "Winter": [
        {"text": "Distribute furs to the poor.",         
         "effect": {"Gold": -30, "Happiness": +25, "Trust": +8}},
    ],
}

# Advisor requests
advisor_requests = [
    {"text": "Invest in granaries to store winter harvests.",
     "effect": {"Gold": -15, "Food": +20, "Trust": +2}},
    {"text": "Raise taxes by 5% to swell the treasury.",
     "effect": {"Gold": +20, "Happiness": -10, "Trust": +3}},
    {"text": "Send diplomats to the eastern kingdom.",
     "effect": {"Gold": -10, "Happiness": +5,  "Trust": +4}},
]

btn_accept = pygame.Rect(WIDTH//2 - 120, 500, 100, 40)
btn_reject = pygame.Rect(WIDTH//2 + 20, 500, 100, 40)
scene = "throne"

# -- SEASONAL SYSTEM ------------------------------------------------------
day_count     = 0
season_index  = 0
season_names  = ["Spring", "Summer", "Autumn", "Winter"]
season_length = 15

season_data = {
    "Spring": {"tint": (60,180,75, 60),  "Happiness": +10},
    "Summer": {"tint": (255,200,80, 60), "Gold":      +20},
    "Autumn": {"tint": (255,140,20, 60), "Food":      +15},
    "Winter": {"tint": (100,150,255,60), "Food":      -20},
}

def choose_request():
    # 20% chance the advisor steps forward
    if random.random() < 0.2:
        req = random.choice(advisor_requests).copy()
        req["source"] = "Advisor"
        return req

    # otherwise a villager, with 30% chance season-themed
    if random.random() < 0.3:
        req = random.choice(seasonal_requests[season_names[season_index]]).copy()
    else:
        req = random.choice(base_requests).copy()
    req["source"] = "Villager"
    return req

current_request = choose_request()

def advance_season():
    global season_index, current_request
    season_index = (season_index + 1) % len(season_names)
    name = season_names[season_index]

    # apply seasonal stat change
    for stat, delta in season_data[name].items():
        if stat != "tint":
            kingdom_stats[stat] = max(0, kingdom_stats[stat] + delta)

    # queue a fresh request at season start
    current_request = choose_request()

# tick one in-game day per real second
DAY_ADVANCE_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(DAY_ADVANCE_EVENT, 1000)

# -- HEALTH CHECKS & OUTCOMES ----------------------------------------------
def game_over(victory=False):
    msg = "Victory! Your reign is legendary!" if victory else "Game Over! Your kingdom has fallen."
    color = (0,255,0) if victory else (255,0,0)
    txt = medieval_big.render(msg, True, color)
    screen.fill((0,0,0))
    screen.blit(txt, ((WIDTH-txt.get_width())//2, (HEIGHT-txt.get_height())//2))
    pygame.display.flip()
    pygame.time.delay(3000)
    pygame.quit()
    sys.exit()

def check_game_state():
    # any critical failure?
    if advisor_trust <= 0 or any(val <= 0 for val in kingdom_stats.values()):
        game_over(False)
    # all stats high = win
    if advisor_trust >= 80 and all(val >= 100 for val in kingdom_stats.values()):
        game_over(True)

# -- HELPERS ---------------------------------------------------------------
def get_advisor_comment():
    g, h, f, t = kingdom_stats["Gold"], kingdom_stats["Happiness"], kingdom_stats["Food"], advisor_trust
    if t < 20:
        return "My faith wavers, Sire…"
    if g < 20:
        return "Our treasury is nearly empty, Sire!"
    if f < 30:
        return "We must secure more food before winter."
    if h > 80:
        return "The people sing your praises, my liege."
    return "All is stable... for now."

def take_screenshot():
    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    fn = f"screenshot_{ts}.png"
    pygame.image.save(screen, fn)
    print(f"Saved {fn}")

def wrap_text(text, font, max_w):
    words = text.split()
    lines, cur = [], words[0]
    for w in words[1:]:
        test = cur + ' ' + w
        if font.size(test)[0] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

# -- DRAWING --------------------------------------------------------------
def draw_throne_room(surf):
    # background + tint
    surf.blit(pygame.transform.scale(throne_bg, (WIDTH,HEIGHT)), (0,0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(season_data[season_names[season_index]]["tint"])
    surf.blit(overlay, (0,0))

    # resource bars
    keys = ["Gold","Happiness","Food"]
    cols = {"Gold":(212,175,55),"Happiness":(0,200,0),"Food":(200,100,0)}
    bw, bh, gx = 200,20,20
    total_w = len(keys)*bw + (len(keys)-1)*gx
    x0, y0 = (WIDTH-total_w)//2, 20
    for i,k in enumerate(keys):
        val = max(0, min(kingdom_stats[k],100))
        fill = int(bw*val/100)
        x = x0 + i*(bw+gx)
        pygame.draw.rect(surf,(50,50,50),(x,y0,bw,bh))
        pygame.draw.rect(surf,cols[k],(x,y0,fill,bh))
        pygame.draw.rect(surf,(200,200,200),(x,y0,bw,bh),2)
        txt = medieval_small.render(f"{k}: {val}",True,(255,255,255))
        surf.blit(txt,(x+(bw-txt.get_width())//2, y0+(bh-txt.get_height())//2))

    # season/day & trust
    sd_txt = medieval_small.render(
        f"{season_names[season_index]}  Day {(day_count%season_length)+1}/{season_length}",
        True,(255,255,255)
    )
    surf.blit(sd_txt,((WIDTH-sd_txt.get_width())//2, y0+bh+10))

    tx, ty, tw, th = WIDTH-250, 20, 200, 15
    pygame.draw.rect(surf,(50,50,50),(tx,ty,tw,th))
    fill = int(tw*advisor_trust/100)
    pygame.draw.rect(surf,(150,150,255),(tx,ty,fill,th))
    trust_txt = medieval_small.render(f"Trust: {advisor_trust}",True,(255,255,255))
    surf.blit(trust_txt,(tx+(tw-trust_txt.get_width())//2, ty-18))

    # characters at bottom
    for img,pos in [(king_img,(50,400)), (advisor_img,(200,400)), (villager_img,(650,400))]:
        surf.blit(pygame.transform.scale(img,(100,150)),pos)

    # scroll + source icon + title
    sw, sh = int(WIDTH*0.75), 300
    sx, sy = (WIDTH-sw)//2, 50
    surf.blit(pygame.transform.smoothscale(scroll_img,(sw,sh)),(sx,sy))

    # source icon & label
    icon = advisor_img if current_request["source"]=="Advisor" else villager_img
    surf.blit(pygame.transform.scale(icon,(50,75)), (sx+10, sy+10))
    title = medieval_big.render(current_request["source"], True, (60,30,0))
    surf.blit(title, (sx+70, sy+20))

    # letter text
    zx, zy, zw, zh = sx+80, sy+90, sw-160, sh-180
    letter = pygame.Surface((zw, zh), pygame.SRCALPHA)
    lines = wrap_text(current_request["text"], medieval_big, zw)
    lh = medieval_big.get_linesize()
    for i,line in enumerate(lines[:zh//lh]):
        txt = medieval_big.render(line, True, (20,20,20))
        letter.blit(txt, (0, i*lh))
    surf.blit(letter, (zx, zy))

    # advisor comment
    cy = zy + len(lines)*lh + 5
    if cy + medieval_small.get_height() <= zy+zh:
        surf.blit(medieval_small.render(get_advisor_comment(), True, (60,30,0)), (zx,cy))

    # buttons
    pygame.draw.rect(surf,(0,150,0),btn_accept,border_radius=4)
    pygame.draw.rect(surf,(150,0,0),btn_reject,border_radius=4)
    surf.blit(medieval_big.render("Accept",True,(255,255,255)),(btn_accept.x+5,btn_accept.y+5))
    surf.blit(medieval_big.render("Reject",True,(255,255,255)),(btn_reject.x+5,btn_reject.y+5))

def draw_map(surf):
    surf.blit(pygame.transform.scale(map_bg,(WIDTH,HEIGHT)),(0,0))
    surf.blit(medieval_big.render("Kingdom Map – Press [T]", True, (255,255,255)), (100,20))

# -- MAIN LOOP -------------------------------------------------------------
clock = pygame.time.Clock()
running = True

while running:
    game_surf.fill((0,0,0))
    if scene == "throne":
        draw_throne_room(game_surf)
    else:
        draw_map(game_surf)

    if fullscreen:
        w, h = screen.get_size()
        screen.blit(pygame.transform.smoothscale(game_surf,(w,h)),(0,0))
    else:
        screen.blit(game_surf,(0,0))
    pygame.display.flip()

    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running = False

        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_m:    scene = "map"
            if ev.key == pygame.K_t:    scene = "throne"
            if ev.key == pygame.K_F12:  toggle_fullscreen()
            if ev.key == pygame.K_F2:   take_screenshot()

        elif ev.type == DAY_ADVANCE_EVENT:
            day_count += 1
            if day_count % season_length == 0:
                advance_season()

        elif ev.type == pygame.MOUSEBUTTONDOWN and scene == "throne":
            if btn_accept.collidepoint(ev.pos) or btn_reject.collidepoint(ev.pos):
                # apply effects
                mult = 1 if btn_accept.collidepoint(ev.pos) else 0.5
                sign = +1 if btn_accept.collidepoint(ev.pos) else -1
                for stat, delta in current_request["effect"].items():
                    change = int(delta * mult) * sign
                    if stat == "Trust":
                        advisor_trust = max(0, min(100, advisor_trust + change))
                    else:
                        kingdom_stats[stat] = max(0, kingdom_stats[stat] + change)
                check_game_state()
                current_request = choose_request()

    clock.tick(60)

pygame.quit()