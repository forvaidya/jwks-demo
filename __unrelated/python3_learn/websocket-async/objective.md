# Webscoket servers and async poll

## Servers 
2 Websockets severs on different ports 
produce events at random interval (in ms) and one of them produce slow
call on_mew (cat) and another on_quak (duck)
(correct the spelling for on_<verb> if any)


## Poll 

Demonstrate asunc poll with proper logging in while true loop and add asyncio.sleep(100 ms) to demonstrate best pactice and main asyncio task groups and run
