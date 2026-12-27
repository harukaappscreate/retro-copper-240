; RETRO COPPER 240: a wall of 16 bricks, in CHIP-8.
; It uses only the upper left 16 x 16 dots of the 64 x 32, because the board has 16 x 16 lights.
; Keys 4 and 6 move, any key serves. Copyright (c) 2026 haruka_apps. MIT License.

x     = v0            ; the ball
y     = v1
dx    = v2
dy    = v3
px    = v4            ; the paddle, left end
t     = v5
n     = v6            ; bricks hit in this wall
score = v7
lives = v8
wait  = v9            ; 60ths of a second for one step of the paddle
turn  = vd            ; the ball moves every second time
k     = va
u     = vb
row   = vc            ; always 15, the row of the paddle

start: ld row, 15
       ld px, 6
       ld score, 0
speed: ld wait, 3
balls: ld lives, 3

wall:  cls
       ld i, brick
       ld n, 0
       ld u, 1              ; 4 rows at y = 1, 3, 5, 7
line:  ld t, 0
one:   drw t, u, 1
       add t, 4
       se t, 16
       jp one
       add u, 2
       se u, 9
       jp line

       call paddle          ; draw the paddle
serve: rnd x, 3             ; the ball stands somewhere on the paddle
       add x, px
       ld y, 14
       call ball
       ld i, font lives     ; how many balls are left (u is still 9)
       ld t, 6
       drw t, u, 5
       ld k, key            ; wait for a key
       drw t, u, 5

loop:  ld delay, wait
       call paddle          ; take the paddle away
       ld k, 4
       sknp k
       add px, 255
       ld k, 6
       sknp k
       add px, 1
       sne px, 255          ; not over the edge
       ld px, 0
       sne px, 13
       ld px, 12
       call paddle
       add turn, 128
       se turn, 0
       jp same

       call ball            ; take the ball away
       sne y, 0
       ld dy, 1
       se y, 14
       jp fly
       ld t, x              ; one row above the paddle: is it there?
       sub t, px
       ld k, 252
       and k, t             ; 0 if t is 0 to 3
       se k, 0
       jp fly
       ld dy, 255
       ld sound, t
       ld dx, 1             ; the right half sends it to the right
       ld k, 2
       and k, t
       sne k, 0
       ld dx, 255
fly:   sne x, 0
       ld dx, 1
       sne x, 15
       ld dx, 255
       add x, dx
       add y, dy
       sne y, 15
       jp miss
       call ball
       sne vf, 0
       jp same
       call ball            ; it met a brick: put the dot back,
       ld t, 12
       and t, x
       ld i, brick
       drw t, y, 1          ; take the brick away,
       call ball
       ld t, 255            ; turn round
       xor dy, t
       add dy, 1
       add score, 1
       ld t, 3
       ld sound, t
       add n, 1
       sne n, 16
       jp next
same:  ld t, delay
       se t, 0
       jp same
       jp loop

next:  se wait, 2           ; all gone: a new wall, a little faster
       add wait, 255
       jp wall

miss:  ld t, 20
       ld sound, t
       add lives, 255
       se lives, 0
       jp serve

       cls                  ; the end: the score
       ld i, digits
       bcd score
       load v2
       ld u, 6
       ld t, 3
       ld i, font v1
       drw t, u, 5
       ld t, 9
       ld i, font v2
       drw t, u, 5
       ld t, key
       jp start

paddle: ld i, bat
       drw px, row, 1
       ret
ball:  ld i, dot
       drw x, y, 1
       ret

bat:   byte 0b11110000
brick: byte 0b11100000
dot:   byte 0b10000000
digits:
