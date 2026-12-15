"""One read-only transition, in order: evaluator, decoder, declarations, transport.

Keep this outside the evaluator whose complete bytes are pinned. An edit to
either end requires a new review. Never build either tuple from a packet.
"""

ARCHIVED_READER = (
    "ae4bae8487a6665b1967775a172b87f2f2ca2c1e0e866a64ebc1ce82225fb6fe",
    "fe32beb8af675eefcfd9586a4d1d0e3ad92bc6163f85ded28b2bf62fa6cb8303",
    "5bcf2cf925799c0d7e8549850a927f7c567e9adcf71c0a06f551d4f1107ca970",
    "e48f6a34a18e2ae52c73749b09a4066cd0fd572f1cb5fbbb30b70fe36ee00ad2",
)
COMPATIBLE_READER = (
    "6e025c9424ba271b6e41ab416419a5b375d489cc2c42c21ceae98ed336818460",
    "fe32beb8af675eefcfd9586a4d1d0e3ad92bc6163f85ded28b2bf62fa6cb8303",
    "7568b81c432330e1010f51901711c4b3cd1e53cf73ee2ea44ffa852ee1f6a444",
    "f3664d75f9fd1371df59d47c78fcdc51adde37457aa802b9f992f09f6fd56c98",
)
